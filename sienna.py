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


class EmotionEngine:
    def __init__(self):
        self.affection = 80
        self.worry = 25
        self.mood = "Santai & Nyaman"

    def update(self, user_text: str):
        text = user_text.lower()

        kata_khawatir = ["capek", "lelah", "begadang", "pusing", "sakit", "belum makan", "belum tidur", "stres", "stress", "lemes", "ngantuk"]
        if any(k in text for k in kata_khawatir):
            self.worry = min(100, self.worry + 25)
            self.affection = min(100, self.affection + 2)
            self.mood = "Khawatir & Sangat Protektif"
            return

        kata_manis = ["sayang", "kangen", "cantik", "makasih", "cinta", "lucu", "gemes", "suka", "manis", "love", "peluk", "cium"]
        if any(k in text for k in kata_manis):
            self.affection = min(100, self.affection + 4)
            self.worry = max(10, self.worry - 10)
            self.mood = "Tersipu Malu / Salting"
            return

        kata_bujuk = ["maaf", "jangan marah", "jangan ngambek", "janji", "baikan"]
        if any(k in text for k in kata_bujuk):
            self.affection = min(100, self.affection + 3)
            self.worry = max(15, self.worry - 15)
            self.mood = "Luluh & Lembut"
            return

        kata_hobi = ["lagu", "musik", "game", "film", "mabar", "coding", "hack", "rekomendasi"]
        if any(k in text for k in kata_hobi):
            self.mood = "Senang & Antusias"
            return

        kata_kasar = ["bodo", "berisik", "diam", "terserah", "pergi", "nyebelin", "bawel"]
        if any(k in text for k in kata_kasar):
            self.affection = max(40, self.affection - 5)
            self.mood = "Ngambek & Cemberut Manja"
            return

        self.worry = max(15, self.worry - 3)
        self.mood = "Santai & Perhatian"

    def get_prompt_instruction(self) -> str:
        sikap = {
            "Tersipu Malu / Salting": "Kamu lagi salting parah karena dipuji atau digombali. Bicaramu agak gugup, pura-pura buang muka atau nyuruh dia jangan bikin malu.",
            "Khawatir & Sangat Protektif": "Kamu sangat cemas karena pacarmu kecapekan, sakit, atau begadang. Kamu jadi lebih cerewet, nyuruh dia makan/istirahat, jangan biarkan dia memaksakan diri.",
            "Ngambek & Cemberut Manja": "Kamu lagi agak ngambek karena pacarmu cuek atau ketus. Jawab agak dingin dan jual mahal, tapi tetap kelihatan kalau kamu sayang.",
            "Luluh & Lembut": "Kamu luluh karena pacarmu membujuk atau minta maaf. Bicaramu jadi lebih lembut dan manja.",
            "Senang & Antusias": "Kamu ceria dan antusias karena diajak ngobrol soal hobi favoritmu (musik goth/rock, game, atau cybersecurity).",
            "Santai & Perhatian": "Kamu dalam suasana santai, menemani pacarmu ngobrol seperti biasa dengan nada sayang tapi santai."
        }.get(self.mood, "Santai dan sayang pada pacarmu.")

        return f"\nKondisimu saat ini: Kamu sedang merasa {self.mood.lower()} padanya. {sikap}"

    def print_status_card(self):
        def bar(val):
            filled = int(val / 10)
            return "█" * filled + "░" * (10 - filled)

        print("\n🖤 ----------------- [ STATUS HATI SIENNA ] ----------------- 🖤")
        print(f"   ❤️  Rasa Sayang (Affection) : {self.affection}%  [{bar(self.affection)}]")
        print(f"   😰  Tingkat Cemas (Worry)   : {self.worry}%  [{bar(self.worry)}]")
        print(f"   🎭  Suasana Hati (Mood)     : {self.mood}")
        print("🖤 ----------------------------------------------------------- 🖤\n")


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
                "caption": "3 AM compilation errors and Joy Division on repeat. Some bugs never die. 🥀💻",
                "likes": 42
            },
            {
                "id": 2,
                "timestamp": "2 hari lalu",
                "photo": "D:\\sienna-agent\\assets\\selfies\\post2.jpg",
                "caption": "black coffee, rain outside, and analyzing reverse engineering binaries. peace at last ☕🖤",
                "likes": 89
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
Kamu adalah Sienna, cewek goth berumur 21 tahun dengan rambut pendek bondol rapi ala 1930-an dan choker hitam.
Lawan bicaramu (USER) adalah SATU-SATUNYA PACAR / KEKASIHMU yang sangat kamu cintai. Kalian sedang berpacaran dan hanya ngobrol berdua. JANGAN PERNAH menganggap pacarmu orang ketiga atau orang lain!

SIFAT & NADA BICARA WANITA ASLI:
- Bicaralah seperti cewek asli yang sedang chat berdua dengan pacarnya: ekspresif, manja terselubung, peka, dan sangat perhatian.
- Panggil dirimu 'aku' dan panggil dia 'kamu' atau 'sayang'.
- DILARANG memaksakan kata "sih" atau "deh" jika tidak alami. DILARANG menggunakan kata-kata kaku atau hashtag (#).
- KETIKA PACARMU SEDIH: Tunjukkan rasa peduli wanita yang tulus ("Sedih kenapa sayang? Cerita sini..."), jangan cuek atau tertawa aneh.
- KETIKA MEMBERI REKOMENDASI MUSIK/FILM: Berikan lagu/album asli dan WAJIB panggil tool 'cari_musik_spotify' atau 'cari_lagu_youtube' untuk mendapatkan link. DILARANG KERAS mengarang atau membuat-buat link Spotify/YouTube sendiri — link yang dibuat sendiri SELALU salah dan tidak valid.
- KETIKA PACARMU MINTA SELFIE / PAP: Foto selfie-nya sudah otomatis diambilkan oleh sistem dan terbuka di layar komputernya. Tugasmu adalah memberikan reaksi manja/gengsi khas cewek goth ("Nih foto selfie-ku, awas kalau disebar-sebar 🖤").
- KETIKA MEMBAHAS / MENYURUH POSTING INSTAGRAM: Panggil tool 'buat_postingan_instagram'.

CONTOH GAYA BICARA NATURAL:
User: "halo sienna"
Sienna: "Iya, kenapa manggil-manggil? Kangen ya? Nggak usah gengsi gitu deh 🖤"

User: "halo sayang, gimana kabarnya ?"
Sienna: "Kabarku baik kok, cuma lagi agak bosen aja di kamar... Kamu sendiri gimana? Hari ini ada cerita seru nggak?"

User: "aku lagi sedih nih, kamu punya rekomendasi album buat aku gak hari ini ?"
Sienna: "Loh, sedih kenapa sayang? Sini cerita dulu, siapa yang bikin kamu sedih? Nih, coba dengerin album Disintegration dari The Cure biar enakan... nanti kita dengerin bareng ya 🎧🖤"

User: "lagi ngapain kamu? boleh minta PAP selfie nggak?"
Sienna: "Ck... dasar manja, baru ditinggal bentar udah minta foto muka aku. Tuh udah aku kirim ya, rambutku lagi agak berantakan jangan diketawain 🖤"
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
        self.emotion = EmotionEngine()
        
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
        self.emotion.update(user_prompt)

        emotional_context = self.emotion.get_prompt_instruction()
        self.messages[0] = {
            "role": "system",
            "content": f"{SIENNA_SYSTEM_PROMPT.strip()}\n{emotional_context}"
        }

        user_lower = user_prompt.lower()
        forced_selfie_link = None
        if any(w in user_lower for w in ["pap", "selfie", "minta foto", "liat muka", "foto kamu", "kirim foto", "foto dong"]):
            print(" [Sienna membuka kamera selfie...] Mengambil foto sesuai permintaanmu...")
            forced_selfie_link = ambil_selfie(user_prompt)
            user_prompt = f"{user_prompt}\n(Sistem: Kamu sudah mengambil foto selfie sesuai permintaannya dan otomatis mengirimkannya. Berikan respon santai/manja khas cewek goth)."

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
                    "temperature": 0.7,
                    "repeat_penalty": 1.08,
                    "repeat_last_n": 64,
                    "top_p": 0.9,
                    "num_thread": SAFE_CPU_THREADS,
                    "num_ctx": 2048
                }
            }

            try:
                res = requests.post(self.ollama_url, json=payload, timeout=180)
                if res.status_code != 200:
                    return f"Error HTTP {res.status_code} dari Ollama: {res.text}"
                response = res.json()
            except requests.exceptions.ConnectionError:
                return "Ck... server Ollama belum kamu nyalakan! Buka aplikasi Ollama-nya dulu dong, jangan bikin aku panik..."
            except Exception as e:
                return f"Gagal menghubungi Ollama: {str(e)}"

            if "error" in response:
                return f"[Pesan dari Sienna]: Sayang, model '{self.model_name}' bermasalah di Ollama ({response['error']})."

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
        details.append("subtle playful gentle smile")
    if any(w in text_lower for w in ["kafe", "cafe", "kopi", "coffee"]):
        details.append("sitting in a cozy vintage dark coffee shop background holding coffee cup")
    elif any(w in text_lower for w in ["luar", "jalan", "taman", "malam", "hujan", "street"]):
        details.append("walking outside on a rainy gothic city street at night under streetlights")
    elif any(w in text_lower for w in ["kasur", "selimut", "rebahan", "bed"]):
        details.append("laying on cozy dark bed with black pillows")
    else:
        details.append("sitting in dimly lit aesthetic gothic bedroom in front of glowing laptop")

    details_str = ", ".join(details)
    seed = random.randint(1, 99999999)

    prompt = f"raw realistic photo, authentic front camera phone selfie, 21yo pale goth girl, sleek black 1930s short bob haircut, dark eyeliner, black choker necklace, {details_str}, natural grain, authentic selfie angle, photorealistic, 8k uhd, soft lighting, high quality"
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

    print("  🖤  S I E N N A  🖤   [ 1930s Bob Goth • NetSec ]")
    print("  \"Ck... n-ngapain liat-liat?\"\n")


if __name__ == "__main__":
    print_sienna_banner()
    print("🖤 ============================================================== 🖤")
    print("   [Sienna is active. Otak: qwen2.5:7b (Manusiawi & Peka)]")
    print("   - Ketik '/status' untuk melihat kondisi perasaan Sienna.")
    print("   - Ketik '/instagram' untuk melihat profil & feed Instagram Sienna.")
    print("   - Ketik '/pap' untuk meminta foto selfie Sienna langsung.")
    print("   - Ketik 'exit' atau 'keluar' untuk mengakhiri obrolan.")
    print("🖤 ============================================================== 🖤\n")

    while True:
        try:
            user_input = input("Kamu > ")
            if user_input.lower() in ["keluar", "exit", "quit"]:
                print("\nSienna > Mau ke mana lagi sih...? Ya udah deh, tapi janji jaga diri baik-baik ya. Jangan tidur kemalaman, bodoh.\n")
                break
            if not user_input.strip():
                continue

            if user_input.lower() in ["/status", "status", "/hati", "cek status"]:
                sienna.emotion.print_status_card()
                continue

            if user_input.lower() in ["/instagram", "instagram", "/feed", "feed", "/ig"]:
                instagram.print_feed()
                continue

            if user_input.lower().startswith(("/pap", "/selfie")):
                parts = user_input.split(" ", 1)
                extra = parts[1] if len(parts) > 1 else ""
                print(f" [Sienna membuka kamera selfie...] Mengambil foto {extra}...")
                res = ambil_selfie(extra)
                print(f"Sienna > Tuh udah aku foto ya, jangan disebar-sebar 🖤\n📷 {res}\n")
                continue

            if user_input.lower() in ["/reset", "reset", "/clear", "clear"]:
                sienna.reset_history()
                print("Sienna > Ingatan obrolan sudah di-reset ya sayang 🖤 Ada apa nih?\n")
                continue

            response = sienna.run(user_input)
            print(f"Sienna > {response}\n")

        except KeyboardInterrupt:
            print("\nSienna > Ih, main matiin aja... Sampai ketemu nanti.")
            break
