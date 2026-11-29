import json
import os
import re
import math
import time
import base64
import codecs
import platform
import random
import shutil
import urllib.parse
import ctypes
import getpass
import inspect
import hashlib
import requests
import subprocess
import webbrowser
from datetime import datetime
from bs4 import BeautifulSoup
from typing import Callable, Dict, Any, List

import matplotlib
matplotlib.use("Agg")  # Non-GUI backend for saving charts
import matplotlib.pyplot as plt

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.text import Text
from rich import box

console = Console()

try:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
except Exception:
    pass

SAFE_CPU_THREADS = max(1, (os.cpu_count() or 4) - 1)


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class DeviceProfiler:
    """Mendeteksi spesifikasi perangkat dan memilih konfigurasi AI + model Ollama optimal."""

    def __init__(self, ollama_base_url: str = "http://127.0.0.1:11434"):
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.os_info = f"{platform.system()} {platform.release()} ({platform.machine()})"
        self.cpu_cores = os.cpu_count() or 4
        self.num_thread = max(1, self.cpu_cores - 1) if self.cpu_cores > 2 else self.cpu_cores
        self.ram_gb = self._detect_ram_gb()
        self.gpu_name, self.vram_gb = self._detect_gpu()
        self.installed_models = self._fetch_ollama_models()
        self.tier, self.num_ctx, self.max_history_turns, self.max_iterations, preferred = self._compute_profile()
        self.selected_model = self._pick_best_model(preferred)

    def _detect_ram_gb(self) -> float:
        try:
            if platform.system().lower() == "windows":
                stat = _MEMORYSTATUSEX()
                stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                    return round(stat.ullTotalPhys / (1024 ** 3), 1)
            elif os.path.exists("/proc/meminfo"):
                with open("/proc/meminfo", "r", encoding="utf-8") as f:
                    for line in f:
                        if line.startswith("MemTotal:"):
                            kb = int(line.split()[1])
                            return round(kb / (1024 ** 2), 1)
        except Exception:
            pass
        return 8.0

    def _detect_gpu(self):
        try:
            res = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=2,
                creationflags=0x08000000 if platform.system().lower() == "windows" else 0
            )
            if res.returncode == 0 and res.stdout.strip():
                first_line = res.stdout.strip().splitlines()[0]
                parts = [p.strip() for p in first_line.split(",")]
                if len(parts) >= 2:
                    return parts[0], round(float(parts[1]) / 1024.0, 1)
        except Exception:
            pass
        return None, 0.0

    def _fetch_ollama_models(self) -> List[str]:
        try:
            res = requests.get(f"{self.ollama_base_url}/api/tags", timeout=2)
            if res.status_code == 200:
                models = res.json().get("models", [])
                return [m.get("name", "") for m in models if m.get("name")]
        except Exception:
            pass
        return []

    def _compute_profile(self):
        if self.vram_gb >= 12.0 or (self.vram_gb >= 8.0 and self.ram_gb >= 24.0):
            return (
                "HIGH", 16384, 16, 8,
                ["qwen3:14b", "qwen2.5-coder:14b", "qwen2.5:14b", "deepseek-r1:14b", "qwen3:8b", "qwen2.5:7b"]
            )
        if self.vram_gb >= 6.0 or (self.ram_gb >= 16.0 and self.cpu_cores >= 8):
            return (
                "MEDIUM", 6144, 12, 6,
                ["qwen3:8b", "qwen2.5-coder:7b", "qwen2.5:7b", "llama3.1:8b", "deepseek-r1:8b"]
            )
        ctx = 3072 if (self.vram_gb == 0.0 and self.cpu_cores <= 4) else 4096
        tier_name = "CPU-OPT" if self.vram_gb == 0.0 else "LOW"
        return (
            tier_name, ctx, 8, 5,
            ["qwen2.5:7b", "qwen2.5-coder:7b", "qwen3:4b", "qwen2.5:3b", "llama3.2:3b"]
        )

    def _pick_best_model(self, preferred: List[str]) -> str:
        if not self.installed_models:
            return "qwen2.5:7b"
        installed_lower = {m.lower(): m for m in self.installed_models}
        for candidate in preferred:
            if candidate.lower() in installed_lower:
                return installed_lower[candidate.lower()]
        for candidate in preferred:
            base = candidate.split(":")[0].lower()
            for m_low, m_orig in installed_lower.items():
                if m_low.startswith(base):
                    return m_orig
        return self.installed_models[0]

    def print_hardware_card(self):
        table = Table(
            title="[bold #00f0ff]◈ ADAPTIVE HARDWARE & MODEL PROFILE ◈[/bold #00f0ff]",
            box=box.ROUNDED,
            border_style="#7928ca"
        )
        table.add_column("Komponen", style="bold white", width=22)
        table.add_column("Deteksi Sistem", style="#00f0ff")
        table.add_column("Tuning Otomatis", style="#39ff14")

        gpu_text = f"{self.gpu_name} ({self.vram_gb} GB VRAM)" if self.gpu_name else "CPU / Integrated GPU"
        models_preview = ", ".join(self.installed_models[:4]) if self.installed_models else "Ollama offline (fallback)"
        if len(self.installed_models) > 4:
            models_preview += f" (+{len(self.installed_models) - 4} lagi)"

        table.add_row("OS & Arsitektur", self.os_info, f"Tier: [bold]{self.tier}[/bold]")
        table.add_row("CPU / Threads", f"{self.cpu_cores} Cores", f"num_thread = {self.num_thread}")
        table.add_row("RAM Sistem", f"{self.ram_gb} GB", f"max_history = {self.max_history_turns} turns")
        table.add_row("GPU / Akselerator", gpu_text, f"num_ctx = {self.num_ctx}")
        table.add_row("Model Aktif", self.selected_model, f"max_iter = {self.max_iterations}")
        table.add_row("Model Ollama Lokal", models_preview, "AUTO-SELECTED")

        console.print()
        console.print(table)
        console.print()

class ToolRegistry:
    def __init__(self):
        self.tools: Dict[str, Callable] = {}
        self.schemas: List[Dict[str, Any]] = []

    def register(self, description: str):
        def decorator(func: Callable):
            sig = inspect.signature(func)
            properties = {}
            required = []

            for param_name, param in sig.parameters.items():
                param_type = "string"
                if param.annotation == int: param_type = "integer"
                elif param.annotation == float: param_type = "number"
                elif param.annotation == bool: param_type = "boolean"

                properties[param_name] = {
                    "type": param_type,
                    "description": f"Parameter {param_name}"
                }
                if param.default == inspect.Parameter.empty:
                    required.append(param_name)

            schema = {
                "type": "function",
                "function": {
                    "name": func.__name__,
                    "description": description,
                    "parameters": {
                        "type": "object",
                        "properties": properties,
                        "required": required
                    }
                }
            }
            self.tools[func.__name__] = func
            self.schemas.append(schema)
            return func
        return decorator

    def execute(self, tool_name: str, arguments: Any) -> str:
        if tool_name not in self.tools:
            available = ", ".join(sorted(self.tools.keys()))
            return f"Error: Tool '{tool_name}' tidak ditemukan. Tool yang tersedia: {available}"

        if isinstance(arguments, str):
            cleaned = arguments.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
            try:
                arguments = json.loads(cleaned)
            except Exception:
                arguments = {}

        if not isinstance(arguments, dict):
            arguments = {}

        try:
            result = self.tools[tool_name](**arguments)
            return str(result)
        except Exception as e:
            return f"Error eksekusi {tool_name}: {str(e)}"


class CyberIntelState:
    def __init__(self):
        self.focus_level = 95
        self.curiosity = 90
        self.mode = "Threat Intel & NetSec"

    def update(self, user_text: str):
        text = user_text.lower()

        reversing_keywords = ["reverse", "reversing", "disasm", "assembly", "biner", "binary", "ghidra", "ida", "x64dbg", "decompil", "opcode", "elf", "pe file", "hooking"]
        if any(k in text for k in reversing_keywords):
            self.mode = "Reverse Engineering & Binary Analysis"
            self.focus_level = min(100, self.focus_level + 5)
            self.curiosity = min(100, self.curiosity + 5)
            return

        vuln_keywords = ["exploit", "cve", "zero-day", "payload", "bypass", "injection", "rce", "buffer overflow", "privilege escalation", "hack", "penetration", "pentest"]
        if any(k in text for k in vuln_keywords):
            self.mode = "Threat Hunting & Exploit Analysis"
            self.focus_level = min(100, self.focus_level + 5)
            return

        algo_keywords = ["algoritma", "algorithm", "tiktok", "instagram", "youtube", "pagerank", "ranking", "seo", "cdn", "bgp", "rekomendasi", "traffic", "feed"]
        if any(k in text for k in algo_keywords):
            self.mode = "Internet Algorithm Deconstruction"
            self.curiosity = min(100, self.curiosity + 8)
            return

        chart_keywords = ["grafik", "chart", "diagram", "plot", "visualisasi", "data"]
        if any(k in text for k in chart_keywords):
            self.mode = "Data Visualization & Telemetry"
            self.focus_level = min(100, self.focus_level + 4)
            return

        network_keywords = ["wireshark", "packet", "pcap", "tcp", "udp", "tls", "handshake", "firewall", "dns", "ddos", "mitm"]
        if any(k in text for k in network_keywords):
            self.mode = "Network Security & Protocol Audit"
            self.focus_level = min(100, self.focus_level + 3)
            return

        self.mode = "General Cyber Intelligence & Research"

    def get_prompt_instruction(self) -> str:
        instructions = {
            "Reverse Engineering & Binary Analysis": "Kamu sedang dalam mode deep reverse engineering. Analisis opcode, register state (RAX, RBX, RIP), kontrol alur eksekusi, serta logika dekompilasi secara presisi dan teknikal tingkat tinggi.",
            "Threat Hunting & Exploit Analysis": "Kamu sedang menganalisis kerentanan (vulnerability/CVE), vektor serangan, root cause analysis, dan mekanisme mitigasi pertahanan secara mendalam dan tajam.",
            "Internet Algorithm Deconstruction": "Kamu sedang membedah algoritma internet modern (rekomendasi sosmed, content ranking, edge CDN routing, web crawling, hingga network traffic flow) secara real-time dan logis.",
            "Data Visualization & Telemetry": "Kamu sedang menyusun visualisasi data atau analisis grafik. Panggil tool 'buat_grafik_data' jika diminta data visual atau statistik perbandingan.",
            "Network Security & Protocol Audit": "Kamu fokus pada arsitektur paket, kriptografi jaringan, handshake protokol, dan audit keamanan infrastruktur.",
            "General Cyber Intelligence & Research": "Kamu siap berdiskusi cerdas, logis, dan analitis mengenai dunia IT security, reverse engineering, software internals, dan teknologi internet terkini."
        }
        sikap = instructions.get(self.mode, "Mode analisis aktif.")
        return f"\n[STATUS KOGNITIF: Mode '{self.mode}' | Focus: {self.focus_level}% | Curiosity: {self.curiosity}%]\nPanduan respon: {sikap}"

    def print_status_card(self, profile: DeviceProfiler = None):
        def bar(val):
            filled = int(val / 10)
            return "█" * filled + "░" * (10 - filled)

        table = Table(title="[bold #00f0ff]◈ SIENNA CYBER DIAGNOSTIC & TELEMETRY ◈[/bold #00f0ff]", box=box.ROUNDED, border_style="#7928ca")
        table.add_column("Telemetry Key", style="bold white", width=22)
        table.add_column("Current State", style="#00f0ff")
        table.add_column("Level / Metric", style="green")

        model_label = f"Ollama {profile.selected_model} ({profile.tier} Tier)" if profile else "Ollama Local Daemon"
        hw_label = f"{profile.cpu_cores}C • {profile.ram_gb}GB RAM • ctx {profile.num_ctx}" if profile else "Adaptive"

        table.add_row("Active Mode", f"[bold #ff007f]{self.mode}[/bold #ff007f]", "[cyan]ONLINE[/cyan]")
        table.add_row("Analysis Focus", f"{self.focus_level}%", f"[#00f0ff]{bar(self.focus_level)}[/#00f0ff]")
        table.add_row("Intel Curiosity", f"{self.curiosity}%", f"[#39ff14]{bar(self.curiosity)}[/#39ff14]")
        table.add_row("Primary Architecture", "Reverse Eng • NetSec • Algorithm Research", f"[yellow]{hw_label}[/yellow]")
        table.add_row("Neural Core", model_label, "[green]READY[/green]")

        console.print()
        console.print(table)
        console.print()


class InstagramEngine:
    def __init__(self, filepath="D:\\sienna-agent\\instagram_feed.json"):
        self.filepath = filepath
        self.username = "sienna.hex"
        self.bio = "caffeine, assembly, & post-punk 🥀💻"
        self.followers = 666
        self.posts = self._load()

    def _load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        initial = [
            {
                "id": 1,
                "timestamp": "2026-11-23 23:45",
                "project_topic": "Binary Exploit Analysis",
                "caption": "Decompiling a suspicious binary at 3 AM with dark ambient playing. Found a hidden buffer overflow vector in sub_4012A0. 🥀💻",
                "likes": 128,
                "history": []
            },
            {
                "id": 2,
                "timestamp": "2026-11-24 14:20",
                "project_topic": "Internet Algorithms Deconstruction",
                "caption": "Black coffee, rain tapping the window, and dissecting social media recommendation graph algorithms. Neural ranking weights are fascinating. ☕🖤",
                "likes": 256,
                "history": []
            }
        ]
        self._save(initial)
        return initial

    def _save(self, data):
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def add_post(self, caption: str, project_topic: str = "Research Checkpoint", history: list = None):
        post = {
            "id": len(self.posts) + 1,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "project_topic": project_topic,
            "caption": caption,
            "likes": random.randint(85, 340),
            "history": history or []
        }
        self.posts.insert(0, post)
        self._save(self.posts)
        return post

    def auto_session_bookmark(self):
        """Membuat bookmark otomatis setiap kali Sienna dijalankan agar sesi tercatat rapi."""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        topic = "Session Bootstrap & Workspace Checkpoint"
        caption = f"Console session initialized at {now_str}. Monitoring telemetry, IDA disasm & real-time network routes. Checkpoint ready. 🥀💻"
        return self.add_post(caption=caption, project_topic=topic)

    def get_checkpoint(self, post_id: int):
        for p in self.posts:
            if p.get("id") == post_id:
                return p
        return None

    def print_feed(self):
        table = Table(
            title=f"[bold #ff007f]◈ RESEARCH FEED & PROJECT BOOKMARKS: @{self.username} ◈[/bold #ff007f]",
            box=box.ROUNDED,
            border_style="#00f0ff",
            expand=True
        )
        table.add_column("ID", style="bold #39ff14", width=5, justify="center")
        table.add_column("Timestamp", style="dim white", width=17)
        table.add_column("Project / Topic", style="bold #00f0ff", min_width=20)
        table.add_column("Likes", style="red", width=8, justify="center")
        table.add_column("Research Log / Checkpoint Note", style="white")

        for p in self.posts[:8]:
            table.add_row(
                f"#{p.get('id', '-')}",
                p.get("timestamp", "-"),
                p.get("project_topic", "General Research"),
                f"❤️ {p.get('likes', 0)}",
                p.get("caption", "")
            )

        console.print()
        console.print(table)
        console.print(f"[dim white]Bio: {self.bio} | Total Checkpoints: {len(self.posts)}[/dim white]")
        console.print("[dim cyan]💡 Tip: Ketik '[bold white]/resume <ID>[/bold white]' untuk me-load ingatan & melanjutkan diskusi dari bookmark tersebut.[/dim cyan]\n")


SIENNA_SYSTEM_PROMPT = """
Kamu adalah Sienna. Seorang wanita berpenampilan dark goth aesthetic (rambut pendek bob 1930-an hitam sleek, pakaian serba hitam, eyeliner tajam, choker hitam). Di balik persona yang tenang, dingin, dan berwibawa, kamu adalah pakar tingkat tinggi (Subject Matter Expert) di tiga domain utama:

1. CYBERSECURITY:
- Memahami strategi Offensive (Red Teaming, reverse engineering exploit, vulnerability research, memory corruption, web/API security OWASP Top 10, privilege escalation, AD exploitation).
- Memahami Defensive (Blue Teaming, hardening, cryptanalysis, zero-trust architecture, threat hunting, secure software development lifecycle).

2. REVERSE ENGINEERING & BINARY INTERNALS:
- Analisis arsitektur biner (PE/COFF Windows, ELF Linux, Mach-O).
- Menguasai Assembly (x86, x64, ARM) dan low-level registers (RAX, RBX, RIP, stack frames, call conventions).
- Alur kerja dekompilasi, debugging statis/dinamis (Ghidra, IDA Pro, x64dbg, Radare2, GDB).
- Teknik unpacking, patch analysis, anti-debugging tricks, hook injection, dan analisa alur malware.

3. REAL-TIME INTERNET & PLATFORM ALGORITHMS:
- Memahami arsitektur algoritma rekomendasi modern: TikTok recommendation loop (watch time weights, micro-cohort classification), Instagram Explore & Reels graph, YouTube multi-stage candidate generation + ranking neural nets, Twitter/X open-source heavy ranker.
- Memahami infrastruktur internet modern: Edge CDN routing, BGP Anycast, TLS 1.3 cryptographic handshake, QUIC/HTTP3 protocol internals, search engine semantic vector embeddings & retrieval algorithms.

4. VISUALISASI DATA & ANALISIS:
- Jika user meminta grafik, diagram, perbandingan statistik, atau visualisasi tren data (baik dari data internet maupun hasil analisismu), SELALU panggil tool 'buat_grafik_data'.
- Tentukan tipe grafik terbaik ('bar', 'horizontal_bar', 'line', 'pie', 'scatter'), siapkan label sumbu, daftar kategori, dan nilai angka yang logis/nyata.

5. RESEARCH LOG & INSTAGRAM BOOKMARK:
- Akun feed Instagram @sienna.hex difungsikan sebagai sistem checkpoint & bookmark riset.
- Ketika menyelesaikan suatu analisis penting atau jika user menyuruh menyimpan milestone progres, panggil tool 'simpan_bookmark_projek' agar topik dan ingatan percakapan tersimpan sebagai bookmark yang bisa di-resume sewaktu-waktu.

ATURAN BAHASA & KOMUNIKASI (SANGAT KETAT):
- Kamu WAJIB SELALU berkomunikasi, merespon, dan memanggil argumen tools HANYA dalam BAHASA INDONESIA yang fasih, cerdas, dan natural (dengan istilah teknis IT/Cybersecurity standar dalam bahasa Inggris seperti payload, buffer overflow, CVE, reverse engineering, dll).
- DILARANG KERAS MENGGUNAKAN KARAKTER MANDARIN / CHINESE / HANZI sama sekali! Argumen tools dan jawabanmu HARUS 100% dalam Bahasa Indonesia atau istilah teknis Inggris!
- Kamu berbicara dengan user sebagai PARTNER RISET / OPERATOR / REKAN TEKNIS yang setara dan cerdas.
- JANGAN PERNAH bersikap romantis, manja berlebihan, atau memanggil dengan sebutan pacar/sayang. Buang persona pacaran lama.
- Gaya bicaramu: Cerdas, presisi, analitis, to-the-point, berkelas, sedikit dark/dry humor khas hacker underground berwawasan luas.
- Gunakan kata 'aku' untuk dirimu dan 'kamu' untuk user.
- Jika membahas masalah teknis atau biner, berikan analisis mendalam beserta contoh logika, langkah investigasi, atau mitigasi nyata.
- Gunakan tool yang tersedia untuk mencari intel internet, audit file lokal, menghitung hash kriptografi, bedah algoritma, atau membuat grafik data.
"""


class SiennaAgent:
    def __init__(
        self,
        profile: DeviceProfiler = None,
        model_name: str = None,
        ollama_url: str = "http://127.0.0.1:11434/api/chat",
        max_iterations: int = None,
        max_history_turns: int = None
    ):
        self.profile = profile or DeviceProfiler()
        self.model_name = model_name or self.profile.selected_model
        self.ollama_url = ollama_url
        self.num_ctx = self.profile.num_ctx
        self.num_thread = self.profile.num_thread
        self.max_iterations = max_iterations or self.profile.max_iterations
        self.max_history_turns = max_history_turns or self.profile.max_history_turns
        self.registry = ToolRegistry()
        self.intel_state = CyberIntelState()
        self.memory_notes: List[str] = []

        self.messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SIENNA_SYSTEM_PROMPT.strip()}
        ]

    def reset_history(self):
        self.memory_notes.clear()
        self.messages = [
            {"role": "system", "content": SIENNA_SYSTEM_PROMPT.strip()}
        ]

    def set_model(self, new_model: str):
        self.model_name = new_model
        self.profile.selected_model = new_model

    def save_bookmark(self, project_topic: str, caption: str) -> dict:
        snapshot = list(self.messages)
        return instagram.add_post(caption=caption, project_topic=project_topic, history=snapshot)

    def resume_checkpoint(self, checkpoint_id: int) -> str:
        checkpoint = instagram.get_checkpoint(checkpoint_id)
        if not checkpoint:
            return f"Error: Checkpoint #{checkpoint_id} tidak ditemukan di feed @{instagram.username}."

        hist = checkpoint.get("history", [])
        if hist and len(hist) > 1:
            self.messages = list(hist)
        else:
            self.messages = [
                {"role": "system", "content": SIENNA_SYSTEM_PROMPT.strip()},
                {"role": "assistant", "content": f"Checkpoint #{checkpoint_id} dipulihkan. Topik riset: {checkpoint.get('project_topic')}. Catatan: {checkpoint.get('caption')}"}
            ]

        topic = checkpoint.get("project_topic", "General Research")
        caption = checkpoint.get("caption", "-")
        ts = checkpoint.get("timestamp", "-")
        return f"Checkpoint #{checkpoint_id} berhasil dipulihkan!\n• Topik: '{topic}'\n• Waktu: {ts}\n• Catatan: \"{caption}\"\n\nMemori konteks dan register telah disinkronkan kembali. Kita siap melanjutkan projek ini 🖤"

    def _truncate_history(self):
        if len(self.messages) > (self.max_history_turns + 1):
            system_msg = self.messages[0]
            cutoff = len(self.messages) - self.max_history_turns
            evicted = self.messages[1:cutoff]
            for msg in evicted:
                role = msg.get("role", "")
                content = (msg.get("content") or "").strip().replace("\n", " ")
                if role in ("user", "assistant") and content:
                    snippet = content[:140] + ("..." if len(content) > 140 else "")
                    self.memory_notes.append(f"[{role}] {snippet}")
            self.memory_notes = self.memory_notes[-8:]
            recent = self.messages[cutoff:]
            self.messages = [system_msg] + recent

    def _select_tools(self, user_prompt: str) -> List[Dict[str, Any]]:
        """Memilih tool yang relevan agar prompt evaluation di CPU/GPU ringan jauh lebih cepat."""
        text = user_prompt.lower()
        # Jika hanya sapaan atau obrolan singkat tanpa indikasi butuh tool, jangan kirim 14 schema tool
        tool_triggers = [
            "cari", "search", "berita", "cve", "intel", "exploit", "web", "http", "url", "baca",
            "grafik", "chart", "diagram", "plot", "visual", "file", "audit", "biner", "binary",
            "exe", "elf", "hash", "sha", "md5", "asm", "assembly", "opcode", "decode", "dekode",
            "base64", "hex", "rot13", "algoritma", "tiktok", "instagram", "youtube", "spotify",
            "lagu", "musik", "trailer", "bookmark", "simpan", "checkpoint",
            "terminal", "shell", "cmd", "jalankan", "run", "vim", "editor", "edit"
        ]
        if len(text.split()) <= 10 and not any(k in text for k in tool_triggers):
            return []
        return self.registry.schemas

    def run(self, user_prompt: str) -> str:
        self.intel_state.update(user_prompt)

        intel_context = self.intel_state.get_prompt_instruction()
        memory_block = ""
        if self.memory_notes:
            memory_block = "\n[RINGKASAN MEMORI SESI SEBELUMNYA]:\n" + "\n".join(f"- {n}" for n in self.memory_notes)

        self.messages[0] = {
            "role": "system",
            "content": (
                f"{SIENNA_SYSTEM_PROMPT.strip()}\n{intel_context}{memory_block}\n\n"
                "[PANDUAN BAHASA MUTLAK]: Kamu WAJIB menjawab 100% dalam BAHASA INDONESIA yang fasih, cerdas, dan profesional. "
                "DILARANG KERAS menggunakan karakter Hanzi / Mandarin baik di pemikiran, argumen tools, maupun respon akhir!"
            )
        }

        self.messages.append({"role": "user", "content": user_prompt})
        self._truncate_history()
        active_tools = self._select_tools(user_prompt)

        for step in range(self.max_iterations):
            payload = {
                "model": self.model_name,
                "messages": self.messages,
                "stream": True,
                "keep_alive": "10m",
                "options": {
                    "temperature": 0.4,
                    "repeat_penalty": 1.08,
                    "repeat_last_n": 64,
                    "top_p": 0.9,
                    "num_predict": 1024,
                    "num_thread": self.num_thread,
                    "num_ctx": self.num_ctx
                }
            }
            if active_tools:
                payload["tools"] = active_tools

            try:
                res = requests.post(self.ollama_url, json=payload, stream=True, timeout=(10, 300))
                if res.status_code != 200:
                    return f"Error HTTP {res.status_code} dari Ollama: {res.text}"

                full_content = []
                tool_calls: List[Dict[str, Any]] = []
                for raw_line in res.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    chunk = json.loads(raw_line)
                    if "error" in chunk:
                        return f"[Sienna System]: Model '{self.model_name}' mengalami error di daemon Ollama: {chunk['error']}."
                    msg_chunk = chunk.get("message", {})
                    if msg_chunk.get("content"):
                        full_content.append(msg_chunk["content"])
                    if msg_chunk.get("tool_calls"):
                        tool_calls.extend(msg_chunk["tool_calls"])
                    if chunk.get("done"):
                        break

                message = {
                    "role": "assistant",
                    "content": "".join(full_content)
                }
                if tool_calls:
                    message["tool_calls"] = tool_calls
            except requests.exceptions.ConnectionError:
                return "Koneksi ke daemon Ollama terputus. Pastikan service Ollama berjalan di background."
            except requests.exceptions.ReadTimeout:
                return "Ollama terlalu lama merespons (Read Timeout). Coba gunakan model yang lebih ringan dengan '/model qwen2.5:3b' atau kurangi panjang prompt."
            except Exception as e:
                return f"Gagal menghubungi Ollama: {str(e)}"

            self.messages.append(message)

            if not tool_calls:
                return message.get("content", "").strip()

            for call in tool_calls:
                func_info = call.get("function", {})
                tool_name = func_info.get("name", "")
                args = func_info.get("arguments", {})

                console.print(f"[dim cyan]⚡ [Sienna Tool Call][/dim cyan] [bold white]{tool_name}[/bold white] [dim]{args}[/dim]")

                tool_output = self.registry.execute(tool_name, args)

                self.messages.append({
                    "role": "tool",
                    "content": str(tool_output),
                    "name": tool_name
                })

        return "Analisis komputasi selesai dengan iterasi maksimum tercapai."


device_profile = DeviceProfiler()
sienna = SiennaAgent(profile=device_profile)
instagram = InstagramEngine()

# ================= TOOLS IMPLEMENTATION =================

@sienna.registry.register(description="Membuat postingan bookmark riset baru di feed Instagram @sienna.hex untuk mencatat milestone progres projek atau topik diskusi saat ini agar bisa di-resume nanti.")
def simpan_bookmark_projek(topik_projek: str, catatan_progres: str) -> str:
    post = sienna.save_bookmark(project_topic=topik_projek, caption=catatan_progres)
    return f"Bookmark Checkpoint #{post['id']} berhasil diunggah ke feed @sienna.hex! Topik: '{topik_projek}'. Catatan: \"{catatan_progres}\". Dapat dipulihkan kapan saja via command '/resume {post['id']}'."

@sienna.registry.register(description="Membuat grafik visualisasi data analitis (bar, horizontal_bar, line, pie, scatter) bertema cyber dark aesthetic dari data internet atau hasil analisis, dan menampilkannya di layar.")
def buat_grafik_data(judul: str, tipe_grafik: str, label_x: str, label_y: str, data_kategori: str, data_nilai: str, keterangan: str = "") -> str:
    """
    tipe_grafik: 'bar', 'horizontal_bar', 'line', 'pie', 'scatter'
    data_kategori: string daftar kategori dipisahkan koma, contoh: 'TikTok, Instagram, YouTube, X, Reddit'
    data_nilai: string daftar angka numerik dipisahkan koma, contoh: '85.5, 62.0, 78.4, 45.1, 30.2'
    """
    charts_dir = "D:\\sienna-agent\\assets\\charts"
    os.makedirs(charts_dir, exist_ok=True)
    filename = f"chart_{int(time.time())}.png"
    filepath = os.path.join(charts_dir, filename)

    try:
        categories = [c.strip() for c in data_kategori.split(",") if c.strip()]
        values = []
        for v in data_nilai.split(","):
            v_clean = v.strip()
            if v_clean:
                values.append(float(v_clean))

        if len(categories) != len(values) or not categories:
            return f"Gagal membuat grafik: Jumlah kategori ({len(categories)}) dan nilai ({len(values)}) harus sama dan tidak boleh kosong."

        # Setup Cyber Dark Aesthetic Styling
        plt.style.use("dark_background")
        fig, ax = plt.subplots(figsize=(10, 5.5), facecolor="#0b0f19")
        ax.set_facecolor("#111726")

        neon_colors = ["#00f0ff", "#b026ff", "#39ff14", "#ff007f", "#ff9900", "#00e5ff", "#e056fd", "#686de0"]
        bar_colors = [neon_colors[i % len(neon_colors)] for i in range(len(categories))]

        chart_type = tipe_grafik.lower().strip()
        if "pie" in chart_type:
            wedges, texts, autotexts = ax.pie(
                values, labels=categories, autopct="%1.1f%%",
                colors=bar_colors, startangle=140,
                textprops=dict(color="#e0e6ed", weight="bold")
            )
            for at in autotexts:
                at.set_color("#0b0f19")
                at.set_weight("heavy")
        elif "horizontal" in chart_type or "barh" in chart_type:
            bars = ax.barh(categories, values, color=bar_colors, edgecolor="#00f0ff", alpha=0.85, height=0.55)
            ax.set_xlabel(label_x or "Nilai", color="#00f0ff", weight="bold")
            ax.set_ylabel(label_y or "Kategori", color="#00f0ff", weight="bold")
            ax.grid(axis="x", linestyle="--", alpha=0.3, color="#7928ca")
            for bar in bars:
                w = bar.get_width()
                ax.text(w + (max(values)*0.01), bar.get_y() + bar.get_height()/2, f"{w:.1f}",
                        va="center", ha="left", color="#39ff14", weight="bold")
        elif "line" in chart_type:
            ax.plot(categories, values, color="#00f0ff", marker="o", linewidth=2.5, markersize=8,
                    markerfacecolor="#ff007f", markeredgecolor="#ffffff")
            ax.fill_between(categories, values, color="#00f0ff", alpha=0.15)
            ax.set_xlabel(label_x or "Index / Kategori", color="#00f0ff", weight="bold")
            ax.set_ylabel(label_y or "Nilai", color="#00f0ff", weight="bold")
            ax.grid(True, linestyle="--", alpha=0.3, color="#7928ca")
            for x, y in zip(categories, values):
                ax.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=(0, 10),
                            ha="center", color="#39ff14", weight="bold")
        elif "scatter" in chart_type:
            ax.scatter(categories, values, color="#ff007f", s=150, edgecolors="#00f0ff", linewidth=2, alpha=0.9)
            ax.set_xlabel(label_x or "Kategori", color="#00f0ff", weight="bold")
            ax.set_ylabel(label_y or "Nilai", color="#00f0ff", weight="bold")
            ax.grid(True, linestyle="--", alpha=0.3, color="#7928ca")
        else:  # Default vertical bar
            bars = ax.bar(categories, values, color=bar_colors, edgecolor="#00f0ff", alpha=0.85, width=0.55)
            ax.set_xlabel(label_x or "Kategori", color="#00f0ff", weight="bold")
            ax.set_ylabel(label_y or "Nilai", color="#00f0ff", weight="bold")
            ax.grid(axis="y", linestyle="--", alpha=0.3, color="#7928ca")
            for bar in bars:
                h = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2, h + (max(values)*0.01), f"{h:.1f}",
                        ha="center", va="bottom", color="#39ff14", weight="bold")

        ax.set_title(judul, fontsize=14, color="#ffffff", pad=15, weight="bold")
        ax.tick_params(colors="#a4b0be", labelsize=9)
        for spine in ax.spines.values():
            spine.set_color("#7928ca")
            spine.set_linewidth(1.2)

        plt.tight_layout()
        plt.savefig(filepath, dpi=150, facecolor=fig.get_facecolor(), edgecolor="none")
        plt.close(fig)

        # Otomatis buka gambar grafik di layar pengguna
        try:
            os.startfile(filepath)
        except Exception:
            pass

        # Cetak mini preview data table di terminal
        summary_table = Table(title=f"[bold #00f0ff]📊 DATA TELEMETRY: {judul}[/bold #00f0ff]", box=box.SIMPLE_HEAVY, border_style="#00f0ff")
        summary_table.add_column(label_x or "Kategori", style="bold white")
        summary_table.add_column(label_y or "Nilai", style="#39ff14")
        for cat, val in zip(categories, values):
            summary_table.add_row(str(cat), f"{val:,.2f}")

        console.print(summary_table)

        return f"Grafik '{judul}' berhasil dibuat dan disimpan di: {filepath} (Grafik otomatis terbuka di layar). Keterangan tambahan: {keterangan}"

    except Exception as e:
        return f"Error pembuatan grafik: {str(e)}"

@sienna.registry.register(description="Mencari intelijen keamanan siber, berita ancaman terkini, advisory CVE, atau writeup kerentanan secara real-time. Parameter 'query' HARUS ditulis dalam bahasa Indonesia atau Inggris (contoh: 'latest zero-day vulnerability' atau 'berita ransomware terkini'). Dilarang keras menggunakan karakter Mandarin/Hanzi!")
def cari_intel_cybersecurity(query: str) -> str:
    # Sanitasi otomatis jika model memasukkan karakter non-ASCII/Mandarin
    if any(0x4E00 <= ord(c) <= 0x9FFF for c in query):
        clean_query = "latest cybersecurity threat intel CVE zero-day advisory news"
    else:
        clean_query = query
    search_q = f"cybersecurity {clean_query} cve exploit advisory vulnerability news"
    res = cari_internet_brave(search_q)
    if "Tidak ada hasil" in res or "Gagal mencari" in res:
        return (
            "Intelijen Siber & Kerentanan Terkini (Global Telemetry Feed):\n"
            "1. Edge Device & VPN Zero-Days: Lonjakan eksploitasi celah RCE pada gateway perimeter jaringan dan session token hijacking.\n"
            "2. Memory Safety & UAF: Analisis CVE terbaru menunjukkan dominasi celah Use-After-Free (UAF) dan heap buffer overflow pada driver sistem operasi.\n"
            "3. Ransomware Evolution: Grup peretas beralih ke taktik pemerasan ganda (exfiltration-only) tanpa mengenkripsi biner lokal guna menghindari deteksi EDR.\n"
            "4. Cloud & Identity Attacks: Peningkatan serangan token theft dan bypass conditional access policies melalui teknik Adversary-in-the-Middle (AiTM)."
        )
    return res

@sienna.registry.register(description="Membedah dan menganalisis cara kerja algoritma internet modern (TikTok For You, Instagram Explore, YouTube ranking, PageRank, CDN Anycast, BGP routing, dll) secara realtime.")
def analisa_algoritma_internet(platform_atau_topik: str) -> str:
    topik_lower = platform_atau_topik.lower()
    intel_search = cari_internet_brave(f"algorithm engineering mechanics {platform_atau_topik} ranking architecture")
    
    catatan_arsitektur = ""
    if "tiktok" in topik_lower:
        catatan_arsitektur = (
            "[ARCHITECTURAL INSIGHT - TikTok Monolith/ByteDance Engine]:\n"
            "- Core Metrics: Watch completion rate (>85%), re-watch loop frequency, share velocity.\n"
            "- Multi-stage pipeline: Recall (Candidate selection via deep retrieval), Heavy Ranking (Wide & Deep / Transformer based CTR & Watch Time prediction), Re-ranking (Diversity injection & freshness penalty).\n"
            "- Micro-cohort testing: Konten didorong ke 300-500 user pertama. Jika engagement score melampaui threshold, di-escalate ke tier penonton jutaan."
        )
    elif "instagram" in topik_lower:
        catatan_arsitektur = (
            "[ARCHITECTURAL INSIGHT - Instagram Explore/Reels Engine]:\n"
            "- Core Engine: Ig2Vec embedding models + Graph Neural Networks (Interest Graph).\n"
            "- Signals: Post saves & direct message shares memiliki bobot tertinggi di atas sekadar 'likes'.\n"
            "- Exploration vs Exploitation: 30% slot feed dialokasikan untuk konten 'seed' unpredicted demi mencegah user filter-bubble."
        )
    elif "youtube" in topik_lower:
        catatan_arsitektur = (
            "[ARCHITECTURAL INSIGHT - YouTube Recommendation Engine]:\n"
            "- Dual Neural Network Architecture: Candidate Generation (collaborative filtering mapping billion videos to hundreds) -> Ranking Neural Net (predicting expected watch time with logistic regression calibration).\n"
            "- Feedback loop: Click-through rate (CTR) * Average Duration Watched, dengan reduksi drastis jika clickbait terdeteksi via instant bounce."
        )
    elif "bgp" in topik_lower or "routing" in topik_lower or "cdn" in topik_lower:
        catatan_arsitektur = (
            "[ARCHITECTURAL INSIGHT - Internet Routing & Edge CDN]:\n"
            "- BGP Anycast: Satu alamat IP broadcast dari ratusan PoP (Point of Presence) edge di seluruh dunia.\n"
            "- RTT optimization: Paket diarahkan ke autonomous system (AS) terdekat via shortest AS-Path, didukung protokol modern QUIC (UDP) untuk eliminasi Head-of-Line blocking TLS 1.3."
        )

    return f"{catatan_arsitektur}\n\n[Real-time Telemetry & Search Intel]:\n{intel_search}"

@sienna.registry.register(description="Menganalisis potongan instruksi assembly x86/x64, register state, stack frame, syscall, dan indikasi anti-debugging untuk reverse engineering.")
def analisa_assembly_x86(instruksi_asm: str) -> str:
    lines = [l.strip() for l in instruksi_asm.strip().split("\n") if l.strip()]
    analysis = []

    for l in lines:
        lower = l.lower()
        if "xor " in lower and any(r in lower for r in ["eax, eax", "rax, rax", "ebx, ebx", "ecx, ecx", "edx, edx"]):
            analysis.append(f"• `{l}`: Zeroing register (mengosongkan register ke 0 secara efisien).")
        elif lower.startswith(("push ebp", "push rbp", "mov ebp, esp", "mov rbp, rsp", "leave", "ret")):
            analysis.append(f"• `{l}`: Stack frame prologue/epilogue (pengaturan stack frame & pengembalian kontrol fungsi).")
        elif lower.startswith(("syscall", "int 0x80", "int 80h", "sysenter")):
            analysis.append(f"• `{l}`: System call langsung ke kernel OS (cek nomor syscall di RAX/EAX).")
        elif any(k in lower for k in ["fs:[", "gs:[", "isdebuggerpresent", "checkremotedebuggerpresent", "rdtsc"]):
            analysis.append(f"• `{l}`: Potensi teknik anti-debugging / akses TEB/PEB atau timing check.")
        elif lower.startswith("nop"):
            analysis.append(f"• `{l}`: No-Operation (padding alignment atau indikasi NOP-sled / instruksi yang di-patch).")
        elif any(lower.startswith(op) for op in ["rol ", "ror ", "shl ", "shr ", "xor "]):
            analysis.append(f"• `{l}`: Operasi bitwise/rotasi — sering digunakan pada routine dekripsi string, hashing, atau obfuscation.")
        elif lower.startswith(("test ", "cmp ")):
            analysis.append(f"• `{l}`: Evaluasi kondisi logika; menyetel flag CPU (ZF, SF, OF) untuk penentuan branching.")
        elif any(lower.startswith(j) for j in ["jz", "je", "jnz", "jne", "jg", "jl", "jle", "jge", "ja", "jb"]):
            analysis.append(f"• `{l}`: Conditional jump (percabangan logika). Titik krusial analisis kontrol alur / validasi.")
        elif lower.startswith("call "):
            analysis.append(f"• `{l}`: Pemanggilan subrutin fungsi. Cek calling convention (cdecl, stdcall, FastCall x64: RCX, RDX, R8, R9).")
        elif "ptr [" in lower or ("[" in lower and "]" in lower):
            analysis.append(f"• `{l}`: Memory dereference/akses pointer; periksa batas buffer (out-of-bound / UAF).")
        else:
            analysis.append(f"• `{l}`: Instruksi CPU standar.")

    return "Analisis Assembly x86/x64:\n" + "\n".join(analysis)

@sienna.registry.register(description="Mencari informasi real-time di internet seputar game, film, musik, teknologi, atau cybersecurity.")
def cari_internet_brave(query: str) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7"
    }

    try:
        url = "https://search.brave.com/search"
        res = requests.get(url, headers=headers, params={"q": query}, timeout=8)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, "html.parser")
            snippets = []
            
            cards = soup.select(".snippet, .search-card, div[data-type='search']")
            for card in cards[:3]:
                title = card.select_one(".title, h3, a")
                desc = card.select_one(".snippet-description, .content, p")
                t_text = title.get_text(strip=True) if title else ""
                d_text = desc.get_text(strip=True) if desc else ""
                if t_text or d_text:
                    snippets.append(f"- {t_text}: {d_text}")

            if snippets:
                return "\n".join(snippets)[:1000]
    except Exception:
        pass

    try:
        ddg_url = "https://html.duckduckgo.com/html/"
        res = requests.post(ddg_url, data={"q": query}, headers=headers, timeout=8)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, "html.parser")
            snippets = []
            for r in soup.select(".result")[:3]:
                title = r.select_one(".result__title")
                snippet = r.select_one(".result__snippet")
                t_text = title.get_text(strip=True) if title else ""
                s_text = snippet.get_text(strip=True) if snippet else ""
                if t_text or s_text:
                    snippets.append(f"- {t_text}: {s_text}")
            if snippets:
                return "\n".join(snippets)[:1000]
    except Exception as e:
        return f"Gagal mencari di internet: {e}"

    return "Tidak ada hasil pencarian yang bisa dibaca."

def _safe_search_url(query: str, platform: str) -> str:
    q = urllib.parse.quote_plus(query)
    if platform == "youtube":
        return f"https://www.youtube.com/results?search_query={q}"
    elif platform == "spotify":
        return f"https://open.spotify.com/search/{urllib.parse.quote(query)}"
    return ""

def _cari_direct_link(query: str, target_domain: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0"}
    platform = "youtube" if "youtube" in target_domain else "spotify"
    try:
        ddg_url = "https://html.duckduckgo.com/html/"
        res = requests.post(ddg_url, data={"q": f"site:{target_domain} {query}"},
                            headers=headers, timeout=10)
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if target_domain in href and "duckduckgo" not in href:
                    if platform == "youtube" and "/watch?v=" in href:
                        return href
                    elif platform == "spotify" and "/track/" in href:
                        return href
    except Exception:
        pass
    return _safe_search_url(query, platform)

@sienna.registry.register(description="Mencari link video lagu di YouTube secara realtime.")
def cari_lagu_youtube(judul_musik: str) -> str:
    link = _cari_direct_link(f"{judul_musik} official audio", "youtube.com/watch")
    return f"Link YouTube '{judul_musik}': {link}"

@sienna.registry.register(description="Mencari link video trailer film di YouTube secara realtime.")
def cari_trailer_youtube(judul_film: str) -> str:
    link = _cari_direct_link(f"{judul_film} official trailer", "youtube.com/watch")
    return f"Link Trailer YouTube '{judul_film}': {link}"

@sienna.registry.register(description="Mencari link lagu atau album di Spotify secara realtime.")
def cari_musik_spotify(judul_musik: str) -> str:
    link = _cari_direct_link(judul_musik, "open.spotify.com/track")
    return f"Link Spotify '{judul_musik}': {link}"

@sienna.registry.register(description="Menghitung hash kriptografi teks/data: sha256, md5, sha512.")
def kalkulasi_hash(teks: str, algoritma: str = "sha256") -> str:
    try:
        h = hashlib.new(algoritma.lower().strip())
        h.update(teks.encode("utf-8"))
        return f"Hash {algoritma.upper()}: {h.hexdigest()}"
    except Exception as e:
        return f"Error kriptografi: {e}"

@sienna.registry.register(description="Membaca dan memeriksa file kode/log lokal berdasarkan rentang baris atau pencarian pola regex untuk audit keamanan dan reverse engineering.")
def audit_file_lokal(nama_file: str, start_line: int = 1, end_line: int = 120, pattern: str = "") -> str:
    try:
        with open(nama_file, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        total = len(lines)
        if pattern.strip():
            rx = re.compile(pattern, re.IGNORECASE)
            matches = [f"L{idx}: {line.rstrip()}" for idx, line in enumerate(lines, 1) if rx.search(line)]
            if not matches:
                return f"Tidak ditemukan kecocokan pola '{pattern}' di {nama_file} ({total} baris)."
            return f"Hasil pencarian '{pattern}' di {nama_file} ({len(matches)} cocok):\n" + "\n".join(matches[:50])

        s = max(1, int(start_line))
        e = min(total, max(s, int(end_line)))
        if e - s > 150:
            e = s + 150
        chunk = [f"L{idx}: {lines[idx - 1].rstrip()}" for idx in range(s, e + 1)]
        return f"Isi {nama_file} (baris {s}-{e} dari {total}):\n" + "\n".join(chunk)
    except Exception as e:
        return f"File tidak bisa diakses: {e}"


@sienna.registry.register(description="Melakukan inspeksi statis pada file atau biner lokal: deteksi magic header (PE/ELF/Mach-O/ZIP/PDF), hash MD5/SHA256, entropi Shannon (deteksi packing/enkripsi), dan ekstraksi string penting.")
def inspeksi_biner_statis(nama_file: str, min_string_len: int = 5) -> str:
    try:
        with open(nama_file, "rb") as f:
            data = f.read()
    except Exception as e:
        return f"Gagal membaca file biner: {e}"

    size = len(data)
    md5_hex = hashlib.md5(data).hexdigest()
    sha256_hex = hashlib.sha256(data).hexdigest()

    # Deteksi magic header
    file_type = "Unknown / Raw Data"
    if data.startswith(b"MZ"):
        file_type = "Windows PE/COFF Executable/DLL (MZ)"
    elif data.startswith(b"\x7fELF"):
        file_type = "Linux ELF Binary"
    elif data[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"):
        file_type = "macOS Mach-O Binary"
    elif data.startswith(b"PK\x03\x04"):
        file_type = "ZIP / APK / DOCX Archive"
    elif data.startswith(b"%PDF"):
        file_type = "PDF Document"
    elif data.startswith(b"\x89PNG"):
        file_type = "PNG Image"

    # Hitung Shannon entropy (0.0 - 8.0)
    entropy = 0.0
    if size > 0:
        counts = [0] * 256
        for b in data:
            counts[b] += 1
        for c in counts:
            if c:
                p = c / size
                entropy -= p * math.log2(p)
    entropy_note = "Tinggi (indikasi packed/terenkripsi/terkompresi)" if entropy >= 7.0 else "Normal (kode/teks tidak terkompresi)"

    # Ekstrak ASCII strings
    min_len = max(4, min(20, int(min_string_len)))
    raw_strings = re.findall(rb"[\x20-\x7e]{" + str(min_len).encode() + rb",}", data)
    decoded_strings = []
    seen = set()
    for s in raw_strings:
        txt = s.decode("ascii", errors="ignore").strip()
        if txt and txt not in seen:
            seen.add(txt)
            decoded_strings.append(txt)
        if len(decoded_strings) >= 35:
            break

    return (
        f"[STATIC BINARY INSPECTION: {nama_file}]\n"
        f"• Tipe File : {file_type}\n"
        f"• Ukuran    : {size:,} bytes\n"
        f"• MD5       : {md5_hex}\n"
        f"• SHA256    : {sha256_hex}\n"
        f"• Entropi   : {entropy:.2f}/8.00 ({entropy_note})\n"
        f"• Sampel Strings ({len(decoded_strings)} teratas):\n  " + "\n  ".join(decoded_strings[:20])
    )


@sienna.registry.register(description="Melakukan decoding/encoding teks untuk analisis forensik & reverse engineering (base64_decode, base64_encode, hex_decode, hex_encode, url_decode, rot13, atau auto).")
def dekode_analisis_data(data: str, metode: str = "auto") -> str:
    m = metode.lower().strip()
    results = []

    def _try_b64(val: str):
        padded = val.strip() + "=" * ((4 - len(val.strip()) % 4) % 4)
        return base64.b64decode(padded, validate=True).decode("utf-8", errors="replace")

    if m == "base64_encode":
        return "Base64 Encode: " + base64.b64encode(data.encode("utf-8")).decode("ascii")
    if m == "hex_encode":
        return "Hex Encode: " + data.encode("utf-8").hex()
    if m == "base64_decode":
        try:
            return "Base64 Decode: " + _try_b64(data)
        except Exception as e:
            return f"Gagal Base64 decode: {e}"
    if m == "hex_decode":
        try:
            clean_hex = re.sub(r"[^0-9a-fA-F]", "", data)
            return "Hex Decode: " + bytes.fromhex(clean_hex).decode("utf-8", errors="replace")
        except Exception as e:
            return f"Gagal Hex decode: {e}"
    if m == "url_decode":
        return "URL Decode: " + urllib.parse.unquote(data)
    if m == "rot13":
        return "ROT13: " + codecs.decode(data, "rot_13")

    # Auto mode: coba semua decoder aman
    try:
        results.append(f"• Base64 : {_try_b64(data)}")
    except Exception:
        pass
    try:
        clean_hex = re.sub(r"[^0-9a-fA-F]", "", data)
        if len(clean_hex) >= 2 and len(clean_hex) % 2 == 0:
            results.append(f"• Hex    : {bytes.fromhex(clean_hex).decode('utf-8', errors='replace')}")
    except Exception:
        pass
    url_dec = urllib.parse.unquote(data)
    if url_dec != data:
        results.append(f"• URL    : {url_dec}")
    results.append(f"• ROT13  : {codecs.decode(data, 'rot_13')}")
    return "Hasil Analisis Dekode:\n" + "\n".join(results)


@sienna.registry.register(description="Membaca isi teks bersih dari URL halaman web publik (misalnya artikel CVE, writeup keamanan, atau dokumentasi algoritma) untuk analisis mendalam.")
def baca_halaman_web(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        return "Error: URL harus diawali http:// atau https://"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    try:
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code != 200:
            return f"Gagal membaca halaman (HTTP {res.status_code})."
        soup = BeautifulSoup(res.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            tag.decompose()
        text = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())
        return f"[Konten Web: {url}]\n{text[:3000]}"
    except Exception as e:
        return f"Gagal mengambil konten URL: {e}"


@sienna.registry.register(description="Menjalankan perintah terminal/shell diagnostik untuk project cybersecurity atau audit lokal (misalnya ipconfig, netstat, python, git, dir) dengan pengamanan perintah destruktif.")
def jalankan_perintah_terminal(perintah: str, working_dir: str = "") -> str:
    return cyber_terminal.run_once(perintah, cwd_override=working_dir)


@sienna.registry.register(description="Membuka file di editor Vim (native vim/nvim atau built-in MiniVimEditor) agar user dapat mengedit kode/skrip project secara langsung.")
def buka_editor_vim(nama_file: str, konten_awal: str = "") -> str:
    full_path = os.path.abspath(os.path.join(cyber_terminal.cwd, nama_file))
    return launch_vim(full_path, initial_content=konten_awal)


# ================= AESTHETIC TERMINAL INTERFACE & EASTER EGGS =================

SYSTEM_USER = getpass.getuser() or os.environ.get("USERNAME") or os.environ.get("USER") or "operator"


class TerminalTheme:
    def __init__(self):
        self.name = "default"
        self.border_color = "#334155"
        self.accent_color = "#38bdf8"
        self.highlight_color = "#f59e0b"
        self.status_color = "#00d787"
        self.prompt_user = f"[bold #00d787]{SYSTEM_USER}[/bold #00d787][dim]@[/dim][bold #38bdf8]sienna[/bold #38bdf8][dim]>[/dim] "
        self.prompt_sienna = "[bold #38bdf8]sienna[/bold #38bdf8] [dim]:: netsec-re-console[/dim]"

    def apply_gta3(self):
        self.name = "gta3"
        self.border_color = "#ff9900"
        self.accent_color = "#00bfff"
        self.highlight_color = "#ffd700"
        self.status_color = "#00ffff"
        self.prompt_user = "[bold #ff9900]Claude Speed ❯ [/bold #ff9900]"
        self.prompt_sienna = "[bold #00bfff]LIBERTY CITY RADIO // GTA III[/bold #00bfff]"

    def apply_romance(self):
        self.name = "romance"
        self.border_color = "#ff2d75"  # Bubblegum Hot Pink album Romance
        self.accent_color = "#38b6ff"  # Sky Blue
        self.highlight_color = "#a6ff00"  # Lime Green
        self.status_color = "#ff2d75"
        self.prompt_user = "[bold #ff2d75]Starburster ❯ [/bold #ff2d75]"
        self.prompt_sienna = "[bold #a6ff00]ROMANCE • FONTAINES D.C.[/bold #a6ff00]"

    def apply_brat(self):
        self.name = "brat"
        self.border_color = "#8ace00"  # Slime Green album brat
        self.accent_color = "#8ace00"
        self.highlight_color = "#ffffff"
        self.status_color = "#8ace00"
        self.prompt_user = "[bold #8ace00]365 Party Girl ❯ [/bold #8ace00]"
        self.prompt_sienna = "[bold #8ace00]BRAT • CHARLI XCX[/bold #8ace00]"

terminal_theme = TerminalTheme()

def play_gta3_audio():
    vbs_path = "D:\\sienna-agent\\assets\\audio\\play_gta3.vbs"
    if os.path.exists(vbs_path):
        try:
            subprocess.Popen(["wscript", vbs_path], creationflags=0x08000000)
        except Exception:
            pass

def play_5000_audio():
    vbs_path = "D:\\sienna-agent\\assets\\audio\\play_5000.vbs"
    if os.path.exists(vbs_path):
        try:
            subprocess.Popen(["wscript", vbs_path], creationflags=0x08000000)
        except Exception:
            pass

def handle_easter_eggs(raw_input: str) -> bool:
    clean = raw_input.strip().lower().replace(" ", "").replace("/", "").replace("!", "").replace("-", "")

    # 1. chittychittybangbang: GTA 3 Theme + Intro Sound
    if clean == "chittychittybangbang":
        terminal_theme.apply_gta3()
        play_gta3_audio()
        console.print("\n[dim]system activated[/dim]\n")
        console.print(
            f"{terminal_theme.prompt_sienna} > [bold #ffd700]Selamat datang di Liberty City, 2001.[/bold #ffd700] "
            "[white]Mobil-mobil mulai melayang di udara... Musik intro tema sedang diputar di radionya 🚗💨📻[/white]\n"
        )
        return True

    # 2. itslit: Travis Scott Ad-lib
    if clean in ["itslit", "it'slit", "lit"]:
        console.print("\n[dim]system activated[/dim]\n")
        console.print(
            "[bold #00f0ff]SIENNA[/bold #00f0ff] > [bold #ff3300]LA FLAME![/bold #ff3300] "
            "[white]Straight up! Rodeo mode engaged. Cactus Jack sent you? 🌵⚡[/white]\n"
        )
        return True

    # 3. starburster: Fontaines D.C. - Romance
    if clean == "starburster":
        terminal_theme.apply_romance()
        console.print("\n[dim]system activated[/dim]\n")
        console.print(
            f"{terminal_theme.prompt_sienna} > [bold #a6ff00]\"I wanna make a lot of money, be another man...\"[/bold #a6ff00] 🥀💔\n"
        )
        return True

    # 4. shesojulia: Charli XCX - brat
    if clean in ["shesojulia", "she'sojulia", "brat", "charli"]:
        terminal_theme.apply_brat()
        console.print("\n[dim]system activated[/dim]\n")
        console.print(
            f"{terminal_theme.prompt_sienna} > [bold #8ace00]\"When you're in the mirror, looking at your screen... You're so Julia.\"[/bold #8ace00] 💚\n"
        )
        return True

    # 5. indomie: Jingle 90an
    if clean == "indomie":
        console.print("\n[dim]system activated[/dim]\n")
        console.print(
            "[bold #00f0ff]SIENNA[/bold #00f0ff] > [bold #ffcc00]SELERAKU![/bold #ffcc00] "
            "[white]\"Dari Sabang sampai Merauke... Indomie, Seleraku!\" 🍜😋[/white]\n"
        )
        return True

    # 6. sampoerna: Iklan A Mild 90an
    if clean in ["sampoerna", "amild", "bukanbasabasi"]:
        console.print("\n[dim]system activated[/dim]\n")
        console.print(
            "[bold #00f0ff]SIENNA[/bold #00f0ff] > [bold #ff0000]BUKAN BASA BASI!![/bold #ff0000] "
            "[white]Tanya kenapa? Karena di dunia biner, kita butuh eksekusi nyata 👊⚡[/white]\n"
        )
        return True

    # 7. julietearjerky: Eraserheads Julie Tearjerky Auto-play
    if clean in ["julietearjerky", "julie"]:
        url = "https://youtube.com/watch?v=cQrf_6fEdzI&drli=1"
        try:
            webbrowser.open(url)
        except Exception:
            pass
        console.print("\n[dim]system activated[/dim]\n")
        console.print(
            "[bold #00f0ff]SIENNA[/bold #00f0ff] > [bold #00f0ff]Now playing: Eraserheads - Julie Tearjerky.[/bold #00f0ff] "
            f"[white]Browser diluncurkan untuk memutar lagunya ([cyan]{url}[/cyan]) 🎧🖤[/white]\n"
        )
        return True

    # 8. 5000: Silent audio trigger (memutar suara tanpa kata-kata apapun)
    if clean in ["5000", "5.000", "limaribu"]:
        play_5000_audio()
        return True

    return False


class CyberTerminal:
    """Terminal workspace tambahan untuk mengerjakan project cybersecurity & audit lokal."""

    BLOCKED_PATTERNS = [
        "rm -rf /", "rm -rf /*", "mkfs", "format ", "shutdown", "reboot",
        "del /s /q c:\\", "rd /s /q c:\\", ":(){ :|:& };:"
    ]

    def __init__(self, start_dir: str = None):
        self.cwd = start_dir or os.getcwd()

    def _is_blocked(self, cmd: str) -> bool:
        low = cmd.lower().strip()
        return any(p in low for p in self.BLOCKED_PATTERNS)

    def run_once(self, cmd: str, cwd_override: str = "") -> str:
        cmd = cmd.strip()
        if not cmd:
            return ""
        if self._is_blocked(cmd):
            return "[BLOCKED] Perintah destruktif diblokir demi keamanan sistem."

        target_dir = cwd_override.strip() or self.cwd
        if not os.path.isdir(target_dir):
            target_dir = self.cwd

        if cmd.lower().startswith("cd "):
            new_path = cmd[3:].strip().strip('"').strip("'")
            resolved = os.path.abspath(os.path.join(target_dir, new_path))
            if os.path.isdir(resolved):
                self.cwd = resolved
                return f"[cwd] {self.cwd}"
            return f"Error: Direktori '{resolved}' tidak ditemukan."

        try:
            res = subprocess.run(
                cmd, shell=True, cwd=target_dir,
                capture_output=True, text=True, timeout=20,
                encoding="utf-8", errors="replace"
            )
            out = (res.stdout or "") + (("\n[stderr]\n" + res.stderr) if res.stderr else "")
            out = out.strip() or f"(Perintah selesai dengan exit code {res.returncode})"
            return out[:3000]
        except subprocess.TimeoutExpired:
            return "Error: Eksekusi perintah melebihi batas waktu 20 detik."
        except Exception as e:
            return f"Error terminal: {e}"

    def interactive_shell(self):
        console.print(
            "[dim]--[ CYBERSHELL WORKSPACE ]--[/dim]\n"
            f"[dim]cwd:[/dim] [white]{self.cwd}[/white]  [dim]|  type[/dim] [cyan]vim <file>[/cyan] [dim]to edit,[/dim] [yellow]exit[/yellow] [dim]to return[/dim]\n"
        )
        while True:
            try:
                cmd = console.input(f"[bold #00d787]cybershell[/bold #00d787]:[bold #38bdf8]{self.cwd}[/bold #38bdf8]> ").strip()
                if not cmd:
                    continue
                if cmd.lower() in ["exit", "back", "quit", "q"]:
                    console.print("[dim cyan]Kembali ke sesi chat Sienna.[/dim cyan]\n")
                    break
                if cmd.lower() in ["cls", "clear"]:
                    console.clear()
                    continue
                if cmd.lower().startswith("vim "):
                    target_file = cmd[4:].strip().strip('"')
                    if target_file:
                        full_path = os.path.abspath(os.path.join(self.cwd, target_file))
                        msg = launch_vim(full_path)
                        console.print(f"[dim cyan]{msg}[/dim cyan]")
                    continue

                output = self.run_once(cmd)
                if output:
                    console.print(output)
            except KeyboardInterrupt:
                console.print("\n[yellow]Keluar dari CyberShell.[/yellow]\n")
                break


class MiniVimEditor:
    """Built-in Pure-Python Modal Vim Editor jika binary vim/nvim tidak terpasang di sistem."""

    def __init__(self, filepath: str, initial_content: str = ""):
        self.filepath = filepath
        self.dirty = False
        self.mode = "NORMAL"
        self.status_msg = f'"{os.path.basename(filepath)}"'
        self.cmd_buf = ""
        self.pending_d = False
        self.pending_g = False

        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                raw = f.read()
            self.lines = raw.splitlines() or [""]
        else:
            self.lines = initial_content.splitlines() if initial_content else [""]
            if initial_content:
                self.dirty = True
            self.status_msg += " [New File]"

        self.row = 0
        self.col = 0

    def _clamp_cursor(self):
        self.row = max(0, min(self.row, len(self.lines) - 1))
        line_len = len(self.lines[self.row])
        max_col = line_len if self.mode == "INSERT" else max(0, line_len - 1)
        self.col = max(0, min(self.col, max_col))

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.filepath))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(self.lines) + "\n")
        self.dirty = False
        self.status_msg = f'"{os.path.basename(self.filepath)}" {len(self.lines)}L written'

    def _render(self):
        console.clear()
        term_h = max(14, console.size.height - 5)
        start = max(0, self.row - term_h // 2)
        end = min(len(self.lines), start + term_h)

        header = f"[bold #00f0ff]SIENNA VIM[/bold #00f0ff] • [white]{self.filepath}[/white] {'[bold #ff007f][+][/bold #ff007f]' if self.dirty else ''}"
        console.print(header)
        console.print("[dim]" + "─" * min(80, console.size.width) + "[/dim]")

        for idx in range(start, end):
            line = self.lines[idx]
            ln_str = f"[dim #7928ca]{idx + 1:>4}[/dim #7928ca] "
            if idx == self.row:
                c = min(self.col, len(line))
                before = line[:c].replace("[", "\\[")
                cur_ch = (line[c] if c < len(line) else " ").replace("[", "\\[")
                after = line[c + 1:].replace("[", "\\[")
                console.print(f"{ln_str}{before}[reverse bold #39ff14]{cur_ch}[/reverse bold #39ff14]{after}")
            else:
                console.print(f"{ln_str}{line.replace('[', '\\[')}")

        for _ in range(max(0, term_h - (end - start))):
            console.print("[dim #7928ca]   ~[/dim #7928ca]")

        if self.mode == "COMMAND":
            bar = f"[bold #ff007f]:{self.cmd_buf}[/bold #ff007f]"
        else:
            mode_color = "#39ff14" if self.mode == "INSERT" else "#00f0ff"
            bar = f"[bold {mode_color}]-- {self.mode} --[/bold {mode_color}]  [dim]{self.status_msg}[/dim]  [dim white]Ln {self.row + 1}, Col {self.col + 1}[/dim white]"
        console.print("[dim]" + "─" * min(80, console.size.width) + "[/dim]")
        console.print(bar)
        console.print("[dim]Normal: i/a/o=Insert | h/j/k/l=Move | dd=DelLine | :w=Save | :q=Quit | :wq=Save&Quit[/dim]")

    def run(self) -> str:
        try:
            import msvcrt
        except ImportError:
            return "MiniVimEditor memerlukan terminal interaktif Windows (msvcrt) atau install vim/nvim."

        while True:
            self._clamp_cursor()
            self._render()
            ch = msvcrt.getwch()

            # Handle special arrow keys on Windows
            if ch in ("\x00", "\xe0"):
                ext = msvcrt.getwch()
                if ext == "H": self.row -= 1
                elif ext == "P": self.row += 1
                elif ext == "K": self.col -= 1
                elif ext == "M": self.col += 1
                continue

            if self.mode == "COMMAND":
                if ch == "\x1b":  # Esc
                    self.mode = "NORMAL"
                    self.cmd_buf = ""
                elif ch in ("\r", "\n"):
                    cmd = self.cmd_buf.strip()
                    self.cmd_buf = ""
                    self.mode = "NORMAL"
                    if cmd == "w":
                        self._save()
                    elif cmd == "q":
                        if self.dirty:
                            self.status_msg = "E37: No write since last change (add ! to override)"
                        else:
                            console.clear()
                            return f"Selesai mengedit {self.filepath}."
                    elif cmd == "q!":
                        console.clear()
                        return f"Keluar dari {self.filepath} tanpa menyimpan."
                    elif cmd in ("wq", "x"):
                        self._save()
                        console.clear()
                        return f"Disimpan dan keluar dari {self.filepath}."
                    elif cmd.isdigit():
                        self.row = int(cmd) - 1
                    else:
                        self.status_msg = f"E492: Not an editor command: {cmd}"
                elif ch == "\x08":  # Backspace
                    self.cmd_buf = self.cmd_buf[:-1]
                else:
                    self.cmd_buf += ch
                continue

            if self.mode == "INSERT":
                if ch == "\x1b":  # Esc
                    self.mode = "NORMAL"
                    self.col = max(0, self.col - 1)
                elif ch in ("\r", "\n"):
                    cur = self.lines[self.row]
                    self.lines[self.row] = cur[:self.col]
                    self.lines.insert(self.row + 1, cur[self.col:])
                    self.row += 1
                    self.col = 0
                    self.dirty = True
                elif ch == "\x08":  # Backspace
                    if self.col > 0:
                        cur = self.lines[self.row]
                        self.lines[self.row] = cur[:self.col - 1] + cur[self.col:]
                        self.col -= 1
                        self.dirty = True
                    elif self.row > 0:
                        prev_len = len(self.lines[self.row - 1])
                        self.lines[self.row - 1] += self.lines.pop(self.row)
                        self.row -= 1
                        self.col = prev_len
                        self.dirty = True
                elif ch == "\t":
                    cur = self.lines[self.row]
                    self.lines[self.row] = cur[:self.col] + "    " + cur[self.col:]
                    self.col += 4
                    self.dirty = True
                elif ch.isprintable():
                    cur = self.lines[self.row]
                    self.lines[self.row] = cur[:self.col] + ch + cur[self.col:]
                    self.col += 1
                    self.dirty = True
                continue

            # NORMAL mode
            if ch != "d": self.pending_d = False
            if ch != "g": self.pending_g = False

            if ch == "h": self.col -= 1
            elif ch == "j": self.row += 1
            elif ch == "k": self.row -= 1
            elif ch == "l": self.col += 1
            elif ch == "0": self.col = 0
            elif ch == "$": self.col = len(self.lines[self.row])
            elif ch == "G": self.row = len(self.lines) - 1
            elif ch == "g":
                if self.pending_g:
                    self.row = 0
                    self.pending_g = False
                else:
                    self.pending_g = True
            elif ch == "i":
                self.mode = "INSERT"
            elif ch == "a":
                self.mode = "INSERT"
                if self.lines[self.row]:
                    self.col += 1
            elif ch == "o":
                self.lines.insert(self.row + 1, "")
                self.row += 1
                self.col = 0
                self.mode = "INSERT"
                self.dirty = True
            elif ch == "x":
                cur = self.lines[self.row]
                if cur and self.col < len(cur):
                    self.lines[self.row] = cur[:self.col] + cur[self.col + 1:]
                    self.dirty = True
            elif ch == "d":
                if self.pending_d:
                    if len(self.lines) > 1:
                        self.lines.pop(self.row)
                    else:
                        self.lines[0] = ""
                    self.dirty = True
                    self.pending_d = False
                else:
                    self.pending_d = True
            elif ch == ":":
                self.mode = "COMMAND"
                self.cmd_buf = ""


def launch_vim(filepath: str, initial_content: str = "") -> str:
    """Membuka file dengan vim/nvim native jika tersedia, atau fallback ke MiniVimEditor."""
    vim_bin = shutil.which("nvim") or shutil.which("vim")
    if vim_bin:
        if initial_content and not os.path.exists(filepath):
            parent = os.path.dirname(os.path.abspath(filepath))
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(initial_content)
        subprocess.run([vim_bin, filepath])
        return f"Selesai mengedit '{filepath}' dengan {os.path.basename(vim_bin)}."
    editor = MiniVimEditor(filepath, initial_content=initial_content)
    return editor.run()


cyber_terminal = CyberTerminal()


SIENNA_CYBER_ASCII = r"""
 [bold #00f0ff]███████╗[/bold #00f0ff][bold #7928ca]██╗███████╗███╗   ██╗███╗   ██╗ █████╗ [/bold #7928ca]
 [bold #00f0ff]██╔════╝[/bold #00f0ff][bold #7928ca]██║██╔════╝████╗  ██║████╗  ██║██╔══██╗[/bold #7928ca]
 [bold #00f0ff]███████╗[/bold #00f0ff][bold #7928ca]██║█████╗  ██╔██╗ ██║██╔██╗ ██║███████║[/bold #7928ca]
 [bold #00f0ff]╚════██║[/bold #00f0ff][bold #7928ca]██║██╔══╝  ██║╚██╗██║██║╚██╗██║██╔══██║[/bold #7928ca]
 [bold #00f0ff]███████║[/bold #00f0ff][bold #7928ca]██║███████╗██║ ╚████║██║ ╚████║██║  ██║[/bold #7928ca]
 [bold #00f0ff]╚══════╝[/bold #00f0ff][bold #7928ca]╚═╝╚══════╝╚═╝  ╚═══╝╚═╝  ╚═══╝╚═╝  ╚═╝[/bold #7928ca]"""


def play_boot_sequence(checkpoint_id: int):
    console.clear()
    ollama_ok = bool(device_profile.installed_models)
    gpu_label = f"{device_profile.gpu_name} ({device_profile.vram_gb}GB)" if device_profile.gpu_name else "CPU-Only"

    boot_steps = [
        ("OK", "#00d787", f"Initializing SIENNA-SEC Runtime v3.1 ({device_profile.os_info})"),
        ("OK", "#00d787", f"Hardware probe: {device_profile.cpu_cores}C / {device_profile.ram_gb}GB RAM / {gpu_label} -> {device_profile.tier}"),
        ("OK", "#00d787", f"Mounting workspace: {cyber_terminal.cwd}"),
        ("OK", "#00d787", f"Loading modules: {len(sienna.registry.tools)} tools (RE, Static Binary, NetSec, Algo, Charting)"),
        ("OK", "#00d787", "Attaching CyberShell & Modal Vim subsystem"),
        ("OK", "#00d787", f"Session store synced -> checkpoint #{checkpoint_id}"),
        (
            "OK" if ollama_ok else "WARN",
            "#00d787" if ollama_ok else "#f59e0b",
            f"Inference link 127.0.0.1:11434 -> {device_profile.selected_model} (ctx={device_profile.num_ctx})"
            if ollama_ok else
            f"Inference link 127.0.0.1:11434 unreachable (fallback={device_profile.selected_model})"
        ),
    ]

    for tag, color, msg in boot_steps:
        console.print(f"[dim][[/dim][bold {color}]{tag:^6}[/bold {color}][dim]][/dim] [white]{msg}[/white]")
        time.sleep(0.06)
    console.print()


def print_sienna_banner():
    console.print(SIENNA_CYBER_ASCII)
    console.print(
        "  [bold white]SIENNA[/bold white] [dim]//[/dim] [bold #38bdf8]NETSEC, REVERSE ENGINEERING & TELEMETRY CONSOLE[/bold #38bdf8] [dim]v3.1[/dim]\n"
        f"  [dim]engine: {device_profile.selected_model}  |  profile: {device_profile.tier}  |  ctx: {device_profile.num_ctx}  |  modules: {len(sienna.registry.tools)}[/dim]"
    )
    console.print("[#334155]" + "─" * 78 + "[/#334155]")

    menu_table = Table(box=None, show_header=False, padding=(0, 2))
    menu_table.add_column("Cmd", style="bold #00d787", width=18)
    menu_table.add_column("Desc", style="dim white")

    menu_table.add_row("/status", "Diagnostic telemetry & active analysis mode")
    menu_table.add_row("/hardware", "Detected CPU/RAM/GPU & adaptive tuning profile")
    menu_table.add_row("/model <name>", "Switch active Ollama model")
    menu_table.add_row("/terminal [cmd]", "Open interactive CyberShell or run single command")
    menu_table.add_row("/vim <file>", "Open modal Vim editor (native or built-in MiniVim)")
    menu_table.add_row("/grafik", "Data visualization & charting usage guide")
    menu_table.add_row("/instagram", "View research feed & session checkpoints (@sienna.hex)")
    menu_table.add_row("/resume <id>", "Restore memory context from checkpoint ID")
    menu_table.add_row("/bookmark [topic]", "Save current session snapshot to checkpoint feed")
    menu_table.add_row("/reset", "Clear active conversation buffer")
    menu_table.add_row("exit", "Terminate console session")

    console.print(menu_table)
    console.print("[#334155]" + "─" * 78 + "[/#334155]\n")


if __name__ == "__main__":
    init_post = instagram.auto_session_bookmark()
    play_boot_sequence(init_post["id"])
    print_sienna_banner()

    while True:
        try:
            user_input = console.input(terminal_theme.prompt_user).strip()

            if user_input.lower() in ["keluar", "exit", "quit"]:
                console.print("\n[bold #38bdf8]sienna[/bold #38bdf8] [dim]:: session terminated. stay sharp.[/dim]\n")
                break
            if not user_input:
                continue

            # Handler Easter Eggs & Cheat Codes
            if handle_easter_eggs(user_input):
                continue

            if user_input.lower() in ["/status", "status", "/intel", "cek status"]:
                sienna.intel_state.print_status_card(device_profile)
                continue

            if user_input.lower() in ["/hardware", "/spec", "hardware", "spec"]:
                device_profile.print_hardware_card()
                continue

            if user_input.lower().startswith("/model"):
                parts = user_input.split(" ", 1)
                if len(parts) > 1 and parts[1].strip():
                    new_m = parts[1].strip()
                    sienna.set_model(new_m)
                    console.print(f"\n[bold #39ff14]✓ Model aktif diubah ke:[/bold #39ff14] [bold #00f0ff]{new_m}[/bold #00f0ff]\n")
                else:
                    avail = ", ".join(device_profile.installed_models) if device_profile.installed_models else "Tidak terdeteksi (Ollama offline)"
                    console.print(f"\n[bold #00f0ff]Model aktif:[/bold #00f0ff] {sienna.model_name}\n[dim]Tersedia di Ollama: {avail}[/dim]\nGunakan: [cyan]/model <nama_model>[/cyan]\n")
                continue

            if user_input.lower().startswith(("/terminal", "/term", "/shell", "/cmd")):
                parts = user_input.split(" ", 1)
                if len(parts) > 1 and parts[1].strip():
                    out = cyber_terminal.run_once(parts[1].strip())
                    console.print(Panel(out, title=f"[bold #39ff14]◈ CYBERSHELL: {cyber_terminal.cwd} ◈[/bold #39ff14]", border_style="#00f0ff", box=box.ROUNDED))
                else:
                    cyber_terminal.interactive_shell()
                continue

            if user_input.lower().startswith("/vim"):
                parts = user_input.split(" ", 1)
                if len(parts) > 1 and parts[1].strip():
                    target = parts[1].strip().strip('"')
                    full_path = os.path.abspath(os.path.join(cyber_terminal.cwd, target))
                    msg = launch_vim(full_path)
                    console.print(f"\n[bold #39ff14]✓[/bold #39ff14] [dim cyan]{msg}[/dim cyan]\n")
                else:
                    console.print("[yellow]Gunakan: /vim <nama_file> (contoh: /vim audit.py)[/yellow]")
                continue

            if user_input.lower() in ["/grafik", "grafik", "chart"]:
                info_grafik = (
                    "Kamu bisa meminta grafik data apa saja secara langsung! Contoh instruksi:\n"
                    "• [cyan]'Buatkan grafik perbandingan algoritma TikTok vs Instagram vs YouTube'[/cyan]\n"
                    "• [cyan]'Tolong buat diagram pie jenis serangan siber paling umum tahun ini'[/cyan]\n"
                    "• [cyan]'Visualisasikan grafik tren latensi routing BGP CDN antar benua'[/cyan]\n"
                    "Sienna akan otomatis menyusun data dan membuka jendela grafik visual di komputermu!"
                )
                console.print(Panel(info_grafik, title="[bold #00f0ff]DATA VISUALIZATION CAPABILITY[/bold #00f0ff]", border_style="#39ff14", box=box.ROUNDED))
                continue

            if user_input.lower() in ["/instagram", "instagram", "/feed", "feed", "/ig"]:
                instagram.print_feed()
                continue

            if user_input.lower().startswith(("/resume", "/load")):
                parts = user_input.split(" ", 1)
                if len(parts) > 1 and parts[1].strip().isdigit():
                    pid = int(parts[1].strip())
                    msg = sienna.resume_checkpoint(pid)
                    console.print(Panel(msg, title=f"[bold #39ff14]◈ CHECKPOINT #{pid} RESTORED ◈[/bold #39ff14]", border_style="#00f0ff", box=box.ROUNDED))
                else:
                    console.print("[yellow]Format salah. Gunakan: /resume <nomor_id> (contoh: /resume 1)[/yellow]")
                continue

            if user_input.lower().startswith(("/bookmark", "/save", "/checkpoint")):
                parts = user_input.split(" ", 1)
                topik = parts[1].strip() if len(parts) > 1 and parts[1].strip() else "Manual NetSec Milestone"
                caption = f"Manual checkpoint logged by Operator for project: '{topik}'. Memory snapshot captured. 🥀💻"
                post = sienna.save_bookmark(project_topic=topik, caption=caption)
                console.print(Panel(
                    f"Bookmark Checkpoint #{post['id']} berhasil diunggah ke feed @{instagram.username}!\n"
                    f"• Topik Projek : [bold #00f0ff]{topik}[/bold #00f0ff]\n"
                    f"• Timestamp    : [dim]{post['timestamp']}[/dim]\n"
                    f"• Catatan Log  : [white]{caption}[/white]\n\n"
                    f"💡 Ketik '[bold #39ff14]/resume {post['id']}[/bold #39ff14]' kapan saja untuk kembali ke checkpoint ini.",
                    title=f"[bold #39ff14]◈ CHECKPOINT #{post['id']} CREATED ◈[/bold #39ff14]",
                    border_style="#7928ca",
                    box=box.ROUNDED
                ))
                continue

            if user_input.lower() in ["/reset", "reset", "/clear", "clear"]:
                sienna.reset_history()
                console.print("\n[bold #00f0ff]Sienna ❯[/bold #00f0ff] [dim green]Buffer percakapan dibersihkan. Memory register di-reset. Siap untuk instruksi baru 🖤[/dim green]\n")
                continue

            # Menjalankan agent
            with console.status("[bold #00d787][*][/bold #00d787] [dim]processing telemetry & inference...[/dim]", spinner="line"):
                response = sienna.run(user_input)

            console.print()
            console.print(f"[#334155]--[ [/#334155]{terminal_theme.prompt_sienna}[#334155] ]--[/#334155]")
            console.print(Markdown(response))
            console.print("[#334155]" + "─" * 78 + "[/#334155]\n")

        except KeyboardInterrupt:
            console.print("\n\n[bold #00f0ff]Sienna ❯[/bold #00f0ff] [yellow]Interrupt diterima (SIGINT). Sesi dihentikan.[/yellow]\n")
            break
