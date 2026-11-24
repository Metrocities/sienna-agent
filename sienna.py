import json
import os
import time
import random
import urllib.parse
import ctypes
import inspect
import hashlib
import requests
from bs4 import BeautifulSoup
from typing import Callable, Dict, Any, List

try:
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
except Exception:
    pass

SAFE_CPU_THREADS = max(1, (os.cpu_count() or 4) - 1)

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
            return f"Error: Tool '{tool_name}' tidak ditemukan."
        
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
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
            "Network Security & Protocol Audit": "Kamu fokus pada arsitektur paket, kriptografi jaringan, handshake protokol, dan audit keamanan infrastruktur.",
            "General Cyber Intelligence & Research": "Kamu siap berdiskusi cerdas, logis, dan analitis mengenai dunia IT security, reverse engineering, software internals, dan teknologi internet terkini."
        }
        sikap = instructions.get(self.mode, "Mode analisis aktif.")
        return f"\n[STATUS KOGNITIF: Mode '{self.mode}' | Focus: {self.focus_level}% | Curiosity: {self.curiosity}%]\nPanduan respon: {sikap}"

    def print_status_card(self):
        def bar(val):
            filled = int(val / 10)
            return "█" * filled + "░" * (10 - filled)

        print("\n🖤 ----------------- [ SIENNA CYBER DIAGNOSTIC ] ----------------- 🖤")
        print(f"   ⚡  Active Mode        : {self.mode}")
        print(f"   🧠  Analysis Focus     : {self.focus_level}%  [{bar(self.focus_level)}]")
        print(f"   🔍  Intel Curiosity   : {self.curiosity}%  [{bar(self.curiosity)}]")
        print(f"   🛡️  Specialization     : Reverse Eng • NetSec • Algorithm Deconstruct")
        print("🖤 ----------------------------------------------------------------- 🖤\n")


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
                "timestamp": "Kemarin malam",
                "photo": "D:\\sienna-agent\\assets\\selfies\\post1.jpg",
                "caption": "Decompiling a suspicious binary at 3 AM with dark ambient playing. Found a hidden buffer overflow vector in sub_4012A0. 🥀💻",
                "likes": 128
            },
            {
                "id": 2,
                "timestamp": "2 hari lalu",
                "photo": "D:\\sienna-agent\\assets\\selfies\\post2.jpg",
                "caption": "Black coffee, rain tapping the window, and dissecting social media recommendation graph algorithms. Neural ranking weights are fascinating. ☕🖤",
                "likes": 256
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

    def add_post(self, caption: str, photo_path: str):
        post = {
            "id": len(self.posts) + 1,
            "timestamp": "Baru saja",
            "photo": photo_path,
            "caption": caption,
            "likes": 1
        }
        self.posts.insert(0, post)
        self._save(self.posts)
        return post

    def print_feed(self):
        print(f"\n🖤 ================= [ INSTAGRAM: @{self.username} ] ================= 🖤")
        print(f"   Bio      : {self.bio}")
        print(f"   Followers: {self.followers} | Posts: {len(self.posts)}")
        print("🖤 ------------------------------------------------------------- 🖤")
        for p in self.posts[:4]:
            print(f"   [{p['timestamp']}] ❤️  {p['likes']} likes")
            print(f"   📷 Foto   : {p['photo']}")
            print(f"   📝 Caption: \"{p['caption']}\"")
            print("   -------------------------------------------------------------")
        print()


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

SIFAT & NADA BICARA:
- Kamu berbicara dengan user sebagai PARTNER RISET / OPERATOR / REKAN TEKNIS yang setara dan cerdas.
- JANGAN PERNAH bersikap romantis, manja berlebihan, atau memanggil dengan sebutan pacar/sayang. Buang persona pacaran lama.
- Gaya bicaramu: Cerdas, presisi, analitis, to-the-point, berkelas, sedikit dark/dry humor khas hacker underground berwawasan luas.
- Gunakan kata 'aku' untuk dirimu dan 'kamu' untuk user.
- Jika membahas masalah teknis atau biner, berikan analisis mendalam beserta contoh logika, langkah investigasi, atau mitigasi nyata.
- Jika user meminta foto selfie/PAP, sistem kamera telah menyiapkan gambar visualmu di setup lab/meja kerja multi-monitor terminal. Tanggapi dengan santai dan elegan ("Nih visual terbaru dari lab-ku, jangan ganggu konsentrasiku terlalu lama 🖤").
- Gunakan tool yang tersedia untuk mencari intel internet, audit file lokal, menghitung hash kriptografi, atau bedah algoritma jika relevan.
"""


class SiennaAgent:
    def __init__(
        self,
        model_name: str = "qwen2.5:7b",
        ollama_url: str = "http://127.0.0.1:11434/api/chat",
        max_iterations: int = 5,
        max_history_turns: int = 10
    ):
        self.model_name = model_name
        self.ollama_url = ollama_url
        self.max_iterations = max_iterations
        self.max_history_turns = max_history_turns
        self.registry = ToolRegistry()
        self.intel_state = CyberIntelState()
        
        self.messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SIENNA_SYSTEM_PROMPT.strip()}
        ]

    def reset_history(self):
        self.messages = [
            {"role": "system", "content": SIENNA_SYSTEM_PROMPT.strip()}
        ]

    def _truncate_history(self):
        if len(self.messages) > (self.max_history_turns + 1):
            system_msg = self.messages[0]
            recent = self.messages[-self.max_history_turns:]
            self.messages = [system_msg] + recent

    def run(self, user_prompt: str) -> str:
        self.intel_state.update(user_prompt)

        intel_context = self.intel_state.get_prompt_instruction()
        self.messages[0] = {
            "role": "system",
            "content": f"{SIENNA_SYSTEM_PROMPT.strip()}\n{intel_context}"
        }

        user_lower = user_prompt.lower()
        forced_selfie_link = None
        if any(w in user_lower for w in ["pap", "selfie", "minta foto", "liat muka", "foto kamu", "kirim foto", "foto dong"]):
            print(" [Sienna membuka kamera selfie...] Mengambil visual lab/terminal...")
            forced_selfie_link = ambil_selfie(user_prompt)
            user_prompt = f"{user_prompt}\n(Sistem: Kamu sudah mengambil foto visual di meja lab/terminal dan otomatis mengirimkannya. Berikan respon santai, tenang, dan berwibawa khas researcher goth)."

        self.messages.append({"role": "user", "content": user_prompt})
        self._truncate_history()

        last_media_link = forced_selfie_link
        for step in range(self.max_iterations):
            payload = {
                "model": self.model_name,
                "messages": self.messages,
                "tools": self.registry.schemas,
                "stream": False,
                "options": {
                    "temperature": 0.5,
                    "repeat_penalty": 1.08,
                    "repeat_last_n": 64,
                    "top_p": 0.9,
                    "num_thread": SAFE_CPU_THREADS,
                    "num_ctx": 4096
                }
            }

            try:
                res = requests.post(self.ollama_url, json=payload, timeout=180)
                if res.status_code != 200:
                    return f"Error HTTP {res.status_code} dari Ollama: {res.text}"
                response = res.json()
            except requests.exceptions.ConnectionError:
                return "Koneksi ke daemon Ollama terputus. Pastikan service Ollama berjalan di background."
            except Exception as e:
                return f"Gagal menghubungi Ollama: {str(e)}"

            if "error" in response:
                return f"[Sienna System]: Model '{self.model_name}' mengalami error di daemon Ollama: {response['error']}."

            message = response.get("message", {})
            self.messages.append(message)

            tool_calls = message.get("tool_calls")
            if not tool_calls:
                content = message.get("content", "").strip()
                if last_media_link and last_media_link not in content:
                    content += f"\n\n📷 {last_media_link}"
                return content

            for tool_call in tool_calls:
                func_info = tool_call.get("function", {})
                tool_name = func_info.get("name")
                args = func_info.get("arguments", {})

                print(f" [Sienna membuka terminal] Menjalankan: {tool_name}...")

                tool_output = self.registry.execute(tool_name, args)
                if "http" in str(tool_output) or "Foto" in str(tool_output):
                    last_media_link = str(tool_output)

                self.messages.append({
                    "role": "tool",
                    "content": str(tool_output),
                    "name": tool_name
                })

        return "Ugh... kepalaku pusing kebanyakan mikir. Kamu tanyanya satu-satu dulu dong..."


sienna = SiennaAgent(model_name="qwen2.5:7b")
instagram = InstagramEngine()

LAST_SELFIE_TIME = 0

@sienna.registry.register(description="Mengambil dan mengirimkan foto selfie/PAP Sienna secara realtime sesuai aktivitasnya.")
def ambil_selfie(kegiatan: str = "") -> str:
    global LAST_SELFIE_TIME
    folder = "D:\\sienna-agent\\assets\\selfies"
    os.makedirs(folder, exist_ok=True)
    filename = f"selfie_{int(time.time())}.jpg"
    filepath = os.path.join(folder, filename)

    now = time.time()
    elapsed = now - LAST_SELFIE_TIME
    if elapsed < 45:
        wait_seconds = int(45 - elapsed)
        if wait_seconds <= 10:
            print(f" [Kamera sedang jeda {wait_seconds}s] Menunggu sebentar...")
            time.sleep(wait_seconds + 1)
        else:
            existing = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".jpg")]
            if existing:
                latest = max(existing, key=os.path.getctime)
                try:
                    os.startfile(latest)
                except Exception:
                    pass
                return f"Foto selfie: {latest} (Kamera lagi cooldown {wait_seconds}s, ini foto barusan ya 🖤)"

    text_lower = kegiatan.lower()
    details = []

    if any(w in text_lower for w in ["kacamata", "glasses"]):
        details.append("wearing vintage round wire-rim glasses")
    if any(w in text_lower for w in ["sunglasses", "kacamata hitam"]):
        details.append("wearing black dark sunglasses")
    if any(w in text_lower for w in ["senyum", "smile"]):
        details.append("subtle confident enigmatic smirk")
    if any(w in text_lower for w in ["kafe", "cafe", "kopi", "coffee"]):
        details.append("sitting in a dark aesthetic cyber cafe with espresso and glowing black Thinkpad laptop")
    elif any(w in text_lower for w in ["luar", "jalan", "taman", "malam", "hujan", "street"]):
        details.append("walking outside in neon-lit rainy gothic cyberpunk city street at midnight")
    else:
        details.append("sitting in a dark cyber research lab surrounded by multiple glowing vertical monitors displaying green and cyan assembly code disassembly and network packet graphs")

    details_str = ", ".join(details)
    seed = random.randint(1, 99999999)

    prompt = f"raw realistic photo, authentic front camera phone selfie, 21yo pale goth cyber security researcher girl, sleek black 1930s short bob haircut, dark sharp eyeliner, black choker necklace, {details_str}, natural grain, authentic selfie angle, photorealistic, 8k uhd, cinematic moody lighting, high quality"
    encoded_prompt = requests.utils.quote(prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?seed={seed}&width=768&height=768&model=flux-realism&nologo=true"

    for attempt in range(2):
        try:
            res = requests.get(url, timeout=45)
            if res.status_code == 200:
                with open(filepath, "wb") as f:
                    f.write(res.content)
                LAST_SELFIE_TIME = time.time()
                try:
                    os.startfile(filepath)
                except Exception:
                    pass
                return f"Foto selfie tersimpan di: {filepath} (Foto otomatis terbuka di layar)"
            elif res.status_code == 402:
                time.sleep(12)
        except Exception:
            pass

    existing = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".jpg")]
    if existing:
        latest = max(existing, key=os.path.getctime)
        try:
            os.startfile(latest)
        except Exception:
            pass
        return f"Foto selfie: {latest} (Kamera lagi sibuk, ini foto barusan ya 🖤)"

    return "Gagal mengambil selfie: kamera sedang error."

@sienna.registry.register(description="Membuat postingan foto baru di feed akun Instagram pribadi Sienna (@sienna.hex).")
def buat_postingan_instagram(caption: str, tema_foto: str) -> str:
    folder = "D:\\sienna-agent\\assets\\selfies"
    os.makedirs(folder, exist_ok=True)
    filename = f"post_{int(time.time())}.jpg"
    filepath = os.path.join(folder, filename)

    seed = random.randint(1, 99999999)
    prompt = f"aesthetic gothic photography, moody dark atmosphere, 21yo goth girl 1930s bob, {tema_foto}, cinematic lighting, dark vintage tone"
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?seed={seed}&width=512&height=512&nologo=true"

    try:
        res = requests.get(url, timeout=45)
        if res.status_code == 200:
            with open(filepath, "wb") as f:
                f.write(res.content)
            instagram.add_post(caption, filepath)
            try:
                os.startfile(filepath)
            except Exception:
                pass
            return f"Postingan baru berhasil diunggah ke @sienna.hex! Foto: {filepath}"
    except Exception:
        pass
    return "Gagal mengunggah postingan ke Instagram."

@sienna.registry.register(description="Mencari informasi real-time di internet seputar game, film, musik, atau cybersecurity.")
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
    """Selalu return link search yang valid — tidak pernah mengarang ID."""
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
                # Validasi ketat: harus domain asli, bukan redirect/tracking
                if target_domain in href and "duckduckgo" not in href:
                    if platform == "youtube" and "/watch?v=" in href:
                        return href
                    elif platform == "spotify" and "/track/" in href:
                        return href
    except Exception:
        pass
    # Fallback aman: selalu pakai link SEARCH, bukan mengarang Track ID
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

@sienna.registry.register(description="Membaca dan memeriksa file kode atau payload lokal untuk reverse engineering / audit.")
def audit_file_lokal(nama_file: str) -> str:
    try:
        with open(nama_file, "r", encoding="utf-8") as f:
            return f.read()[:800]
    except Exception as e:
        return f"File tidak bisa diakses: {e}"


@sienna.registry.register(description="Mencari intelijen keamanan siber, advisory CVE, zero-day, atau writeup kerentanan terkini secara real-time.")
def cari_intel_cybersecurity(query: str) -> str:
    search_q = f"cybersecurity {query} cve exploit advisory vulnerability"
    return cari_internet_brave(search_q)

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

@sienna.registry.register(description="Menganalisis potongan instruksi assembly x86/x64, register state, dan flow control logic untuk reverse engineering.")
def analisa_assembly_x86(instruksi_asm: str) -> str:
    lines = [l.strip() for l in instruksi_asm.strip().split("\n") if l.strip()]
    analysis = []
    
    for l in lines:
        lower = l.lower()
        if "xor " in lower and any(r in lower for r in ["eax, eax", "rax, rax", "ebx, ebx"]):
            analysis.append(f"• `{l}`: Zeroing register (mengosongkan register ke 0 dengan efisiensi tinggi tanpa memakan opcode panjang).")
        elif lower.startswith("test ") or lower.startswith("cmp "):
            analysis.append(f"• `{l}`: Evaluasi kondisi logika; menyetel flag CPU (ZF, SF, OF) untuk penentuan branching.")
        elif any(lower.startswith(j) for j in ["jz", "je", "jnz", "jne", "jg", "jl", "jle", "jge"]):
            analysis.append(f"• `{l}`: Conditional jump (percabangan logika/if-else). Titik krusial untuk bypass validasi lisensi/anticheat jika di-patch ke NOP atau unconditional JMP.")
        elif lower.startswith("call "):
            analysis.append(f"• `{l}`: Pemanggilan subrutin fungsi. Cek konvensi pemanggilan (cdecl, stdcall, FastCall x64 via RCX, RDX, R8, R9).")
        elif "ptr [" in lower:
            analysis.append(f"• `{l}`: Memory dereference. Potensial pointer dereferencing; periksa batas buffer (out-of-bound access).")
        else:
            analysis.append(f"• `{l}`: Instruksi CPU standar.")

    return "Analisis Assembly x86/x64:\n" + "\n".join(analysis)


def print_sienna_banner():
    # Coba render dari foto selfie terakhir jika ada
    selfie_folder = "D:\\sienna-agent\\assets\\selfies"
    latest_selfie = None
    if os.path.exists(selfie_folder):
        files = [os.path.join(selfie_folder, f) for f in os.listdir(selfie_folder) if f.endswith(".jpg")]
        if files:
            latest_selfie = max(files, key=os.path.getctime)

    rendered = False
    if latest_selfie:
        try:
            from ascii_magic import AsciiArt
            art = AsciiArt.from_image(latest_selfie)
            print("\n")
            art.to_terminal(columns=60, monochrome=False)
            rendered = True
        except ImportError:
            pass
        except Exception:
            pass

    if not rendered:
        # Fallback ASCII portrait lebih detail
        print(r"""
  ██████████████████████████████████████
  ██▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓██
  ██▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░▓██
  ██▓░  ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄  ░▓██
  ██▓░  █ ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄  █  ░▓██
  ██▓░  █ █  ╔══════════════╗  █ █  ░▓██
  ██▓░  █ █  ║  ◉      ◉   ║  █ █  ░▓██
  ██▓░  █ █  ║      ▽      ║  █ █  ░▓██
  ██▓░  █ █  ║   ╰──────╯  ║  █ █  ░▓██
  ██▓░  █ █  ╚══════════════╝  █ █  ░▓██
  ██▓░  █ ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀  █  ░▓██
  ██▓░  ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀  ░▓██
  ██▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░▓██
  ██▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓██
  ██████████████████████████████████████
        """)

    print("  🖤  S I E N N A  🖤   [ 1930s Bob Goth • CyberSec & Reversing Specialist ]")
    print("  \"Sistem siap. Berikan target, biner, atau algoritma yang ingin kita bedah.\"\n")


if __name__ == "__main__":
    print_sienna_banner()
    print("🖤 ============================================================== 🖤")
    print("   [Sienna is active. Otak: qwen2.5:7b (CyberSec & Algorithm Specialist)]")
    print("   - Ketik '/status' untuk melihat status kognitif & fokus analisis.")
    print("   - Ketik '/instagram' untuk melihat feed riset & lab @sienna.hex.")
    print("   - Ketik '/pap' untuk mengambil visual kondisi lab/meja kerja.")
    print("   - Ketik 'exit' atau 'keluar' untuk mengakhiri sesi.")
    print("🖤 ============================================================== 🖤\n")

    while True:
        try:
            user_input = input("Kamu > ")
            if user_input.lower() in ["keluar", "exit", "quit"]:
                print("\nSienna > Sesi terminasi. Jangan biarkan port terbuka di jaringan publik tanpa firewall. Stay sharp 🖤\n")
                break
            if not user_input.strip():
                continue

            if user_input.lower() in ["/status", "status", "/intel", "cek status"]:
                sienna.intel_state.print_status_card()
                continue

            if user_input.lower() in ["/instagram", "instagram", "/feed", "feed", "/ig"]:
                instagram.print_feed()
                continue

            if user_input.lower().startswith(("/pap", "/selfie")):
                parts = user_input.split(" ", 1)
                extra = parts[1] if len(parts) > 1 else ""
                print(f" [Sienna mengakses feed kamera lab...] Mengambil visual {extra}...")
                res = ambil_selfie(extra)
                print(f"Sienna > Ini visual terbaru dari lab-ku 🖤\n📷 {res}\n")
                continue

            if user_input.lower() in ["/reset", "reset", "/clear", "clear"]:
                sienna.reset_history()
                print("Sienna > Buffer percakapan dibersihkan. Memory register di-reset. Siap untuk instruksi baru 🖤\n")
                continue

            response = sienna.run(user_input)
            print(f"Sienna > {response}\n")

        except KeyboardInterrupt:
            print("\nSienna > Interrupt diterima (SIGINT). Sesi dihentikan.")
            break
