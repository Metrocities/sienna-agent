```
 ███████╗██╗███████╗███╗   ██╗███╗   ██╗  █████╗
 ██╔════╝██║██╔════╝████╗  ██║████╗  ██║ ██╔══██╗
 ███████╗██║█████╗  ██╔██╗ ██║██╔██╗ ██║ ███████║
 ╚════██║██║██╔══╝  ██║╚██╗██║██║╚██╗██║ ██╔══██║
 ███████║██║███████╗██║ ╚████║██║ ╚████║ ██║  ██║
 ╚══════╝╚═╝╚══════╝╚═╝  ╚═══╝╚═╝  ╚═══╝ ╚═╝  ╚═╝
```

<div align="center">

**NETSEC, REVERSE ENGINEERING & TELEMETRY CONSOLE v3.1**

---

![Platform](https://img.shields.io/badge/platform-Windows-blue?style=for-the-badge&logo=windows)
![Platform](https://img.shields.io/badge/platform-Linux-orange?style=for-the-badge&logo=linux)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python)
![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-green?style=for-the-badge)
![Tools](https://img.shields.io/badge/AI%20Tools-16%20Modules-purple?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-brightgreen?style=for-the-badge)
![Status](https://img.shields.io/badge/status-Active-00d787?style=for-the-badge)

![Model](https://img.shields.io/badge/engine-qwen2.5%3A7b-blueviolet?style=flat-square)
![Tier](https://img.shields.io/badge/adaptive%20tier-CPU--OPT%20%7C%20MEDIUM%20%7C%20HIGH-informational?style=flat-square)
![No Subscription](https://img.shields.io/badge/subscription-NONE-success?style=flat-square)
![Offline](https://img.shields.io/badge/inference-100%25%20Local%20Offline-00d787?style=flat-square)

</div>

---

## Overview

**Sienna** adalah AI Agent terminal open-source untuk **cybersecurity, reverse engineering, analisis algoritma internet real-time, dan data telemetry**. Berjalan sepenuhnya secara **lokal** menggunakan [Ollama](https://ollama.com/) — tanpa cloud, tanpa subscription, tanpa biaya API.

Sienna dirancang sebagai *operator console* profesional: tampilan minimal ala security tool, booting sequence bertahap, adaptive profiling terhadap spesifikasi hardware, serta 16 built-in tools yang bisa dipanggil agent secara otonom berdasarkan konteks percakapan.

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Commands](#commands)
- [AI Tools Reference](#ai-tools-reference)
- [Easter Eggs](#easter-eggs)
- [Adaptive Hardware Profiling](#adaptive-hardware-profiling)
- [Project Structure](#project-structure)
- [License](#license)

---

## Features

### Core Capabilities

| Kategori | Detail |
|---|---|
| 🔐 **Cybersecurity** | Threat intel, CVE advisory, exploit analysis, network security audit |
| 🔬 **Reverse Engineering** | x86/x64 assembly analysis, anti-debugging detection, binary static inspection |
| 📡 **Internet Algorithms** | TikTok/Instagram/YouTube ranking engine, BGP routing, CDN Anycast, TLS 1.3 |
| 📊 **Data Visualization** | Cyber dark-aesthetic charts (bar, line, pie, scatter) via matplotlib |
| 🖥️ **CyberShell** | Built-in interactive terminal workspace langsung di dalam console |
| 📝 **Vim Editor** | Modal editor built-in (MiniVim) atau native `vim`/`nvim` jika tersedia |
| 💾 **Session Memory** | Rolling summarization + Instagram-style checkpoint system (`@sienna.hex`) |
| 🧠 **Adaptive AI** | Auto-deteksi CPU/RAM/GPU untuk memilih model dan tuning terbaik |

### UI / Console

- **Kernel-style booting sequence** saat startup — menampilkan hardware probe, module count, dan status koneksi Ollama baris per baris.
- **Logo ASCII art SIENNA** dengan warna `#00f0ff` / `#7928ca` di terminal.
- **Prompt dinamis** menggunakan username sistem OS aktif (`<username>@sienna>`).
- **Smart tool filtering**: chat ringan tidak mengirim 16 schema JSON ke model, hanya dikirim saat konteks teknis terdeteksi.
- **Streaming response**: output ditampilkan bertahap, tidak freeze sambil menunggu model selesai generate.

---

## Architecture

```
sienna.py
│
├── DeviceProfiler         → Deteksi hardware & pemilihan model Ollama adaptif
├── ToolRegistry           → Dekorator registrasi tools + JSON schema generator
├── CyberIntelState        → Mode analisis dinamis berdasarkan keyword konteks
├── SiennaAgent            → Core LLM loop (stream, tool-call, memory, truncation)
├── InstagramEngine        → Sistem checkpoint & session bookmark (@sienna.hex)
├── CyberTerminal          → Shell interaktif bawaan dengan safety blocker
├── MiniVimEditor          → Modal editor Vim pure-Python (fallback jika vim tidak ada)
└── TerminalTheme          → Tema UI + Easter egg theme switcher
```

**Flow eksekusi satu turn:**
```
user input
  → handle_easter_eggs()
  → /command handlers (status, hardware, model, terminal, vim, ...)
  → SiennaAgent.run()
      → CyberIntelState.update()     (deteksi mode)
      → _select_tools()              (filter tool schemas)
      → Ollama HTTP Stream           (inference lokal)
      → ToolRegistry.execute()       (tool call loop, maks. 5-8x)
      → konsol output (Markdown)
```

---

## Requirements

```
Python        >= 3.10
Ollama        >= 0.3.x   (daemon berjalan di background, port 11434)
```

**Python packages:**
```
requests
beautifulsoup4
matplotlib
rich
```

**Opsional (untuk fitur lebih lanjut):**
```
nvidia-smi   → deteksi GPU VRAM otomatis (sudah termasuk dalam driver NVIDIA)
vim / nvim   → editor Vim native (jika tidak ada, fallback ke MiniVim built-in)
```

---

## Installation

**1. Clone atau download project:**
```bash
git clone https://github.com/youruser/sienna-agent.git
cd sienna-agent
```

**2. Install dependencies Python:**
```bash
pip install requests beautifulsoup4 matplotlib rich
```

**3. Install dan jalankan Ollama:**
```bash
# Download dari https://ollama.com
ollama pull qwen2.5:7b
```
> Model lain yang direkomendasikan: `qwen2.5-coder:7b`, `qwen3:8b`, `llama3.1:8b`

**4. Jalankan Sienna:**
```bash
python sienna.py
# atau double-klik sienna.bat (Windows)
```

---

## Usage

Setelah booting sequence selesai dan banner tampil, kamu langsung bisa mengetik percakapan atau perintah.

**Contoh percakapan:**
```
yelyeah@sienna> analisa buffer overflow di fungsi sub_4012A0
yelyeah@sienna> buatkan grafik pie jenis serangan siber paling umum 2024
yelyeah@sienna> bedah algoritma rekomendasi TikTok For You Page
yelyeah@sienna> decode string ini: U2llbm5h Q3liZXI=
yelyeah@sienna> cari berita zero-day terbaru
```

---

## Commands

| Command | Deskripsi |
|---|---|
| `/status` | Diagnostic telemetry: mode analisis aktif, focus %, curiosity % |
| `/hardware` | Kartu spesifikasi hardware terdeteksi & profil AI adaptif |
| `/model <name>` | Ganti model Ollama aktif secara live (contoh: `/model qwen3:8b`) |
| `/terminal` | Buka CyberShell interaktif (workspace terpisah, mendukung semua perintah OS) |
| `/terminal <cmd>` | Jalankan satu perintah langsung dari chat (contoh: `/terminal netstat -ano`) |
| `/vim <file>` | Buka file di modal Vim editor (native atau MiniVim built-in) |
| `/grafik` | Panduan cara meminta visualisasi data ke Sienna |
| `/instagram` | Tampilkan feed checkpoint riset `@sienna.hex` |
| `/resume <id>` | Load memori & konteks dari nomor checkpoint |
| `/bookmark [topik]` | Simpan snapshot percakapan saat ini sebagai checkpoint baru |
| `/reset` | Bersihkan buffer percakapan (memory register di-reset) |
| `exit` / `quit` | Terminasi sesi konsol |

---

## AI Tools Reference

Sienna memiliki **16 tools** yang dapat dipanggil secara otonom berdasarkan konteks percakapan:

| Tool | Fungsi |
|---|---|
| `cari_intel_cybersecurity` | Pencarian threat intel, CVE, exploit advisory real-time |
| `analisa_algoritma_internet` | Membedah arsitektur algoritma platform (TikTok, IG, YT, BGP, CDN) |
| `analisa_assembly_x86` | Analisis instruksi assembly x86/x64: opcode, anti-debug, stack frame, syscall |
| `inspeksi_biner_statis` | Inspeksi statis file/biner: magic header, MD5/SHA256, entropi Shannon, string extraction |
| `dekode_analisis_data` | Decoder forensik: `base64`, `hex`, `url`, `rot13`, atau `auto` |
| `audit_file_lokal` | Baca file lokal per rentang baris atau pencarian pola regex |
| `baca_halaman_web` | Ambil teks bersih dari URL publik (writeup CVE, dokumentasi, dll.) |
| `buat_grafik_data` | Generate chart cyber dark-aesthetic (bar, horizontal\_bar, line, pie, scatter) |
| `jalankan_perintah_terminal` | Eksekusi perintah OS/shell diagnostik dengan safety blocker |
| `buka_editor_vim` | Buka file di Vim untuk editing kode/skrip langsung |
| `cari_internet_brave` | Web search (Brave → DuckDuckGo fallback) |
| `cari_lagu_youtube` | Cari link video lagu di YouTube |
| `cari_trailer_youtube` | Cari link trailer film di YouTube |
| `cari_musik_spotify` | Cari link lagu/album di Spotify |
| `kalkulasi_hash` | Hitung hash kriptografi (SHA256, MD5, SHA512) |
| `simpan_bookmark_projek` | Buat checkpoint riset baru di feed `@sienna.hex` |

---

## Easter Eggs

Sienna memiliki 8 easter egg tersembunyi. Ketik salah satu kode berikut di prompt:

| Kode | Efek |
|---|---|
| `chittychittybangbang` | Aktifkan tema GTA III + putar `gta3_intro.mp3` |
| `starburster` | Aktifkan tema Romance (Fontaines D.C.) |
| `shesojulia` / `brat` / `charli` | Aktifkan tema brat (Charli XCX) |
| `itslit` | Travis Scott ad-lib easter egg |
| `indomie` | Jingle Indomie 90an |
| `sampoerna` / `amild` | Iklan A Mild *Bukan Basa Basi* |
| `julietearjerky` / `julie` | Buka YouTube: Eraserheads - Julie Tearjerky |
| `5000` / `limaribu` | Putar audio `5000.mp3` secara silent di background |

---

## Adaptive Hardware Profiling

Saat startup, `DeviceProfiler` mendeteksi spesifikasi perangkat dan memilih konfigurasi AI optimal secara otomatis:

| Tier | Kondisi | `num_ctx` | `max_history` | `max_iter` | Model Prioritas |
|---|---|---|---|---|---|
| **HIGH** | VRAM ≥ 12GB atau RAM ≥ 24GB | 16384 | 16 | 8 | `qwen3:14b`, `qwen2.5-coder:14b` |
| **MEDIUM** | VRAM ≥ 6GB atau CPU ≥ 8C + RAM ≥ 16GB | 6144 | 12 | 6 | `qwen3:8b`, `qwen2.5-coder:7b` |
| **CPU-OPT** | CPU-only, 4 core | 3072 | 8 | 5 | `qwen2.5:7b`, `qwen2.5-coder:7b` |

Gunakan `/hardware` untuk melihat hasil deteksi dan `/model <nama>` untuk override manual.

---

## Project Structure

```
sienna-agent/
│
├── sienna.py               # Core agent — semua logika, tools, UI
├── sienna.bat              # Windows launcher (double-klik untuk jalankan)
├── instagram_feed.json     # Persistent storage checkpoint @sienna.hex
│
└── assets/
    ├── audio/
    │   ├── 5000.mp3
    │   ├── gta3_intro.mp3
    │   ├── play_5000.vbs
    │   └── play_gta3.vbs
    ├── charts/             # Output grafik yang di-generate (PNG)
    └── selfies/            # Aset gambar (legacy)
```

---

## License

```
MIT License

Copyright (c) 2026 sienna-agent contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<div align="center">

```
 sienna@sec-lab> _
```

*Built for research, reverse engineering, and understanding how things work at the lowest level.*

</div>
