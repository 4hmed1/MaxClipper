# MaxClipper v17.0.0

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Release: v17.0.0](https://img.shields.io/badge/Release-v17.0.0-blue.svg)](https://github.com/4hmed1/MaxClipper/releases/tag/v17.0.0)
[![Python: 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/release/python-3100/)
[![GitHub Stars](https://img.shields.io/github/stars/4hmed1/MaxClipper?style=social)](https://github.com/4hmed1/MaxClipper/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/4hmed1/MaxClipper?style=social)](https://github.com/4hmed1/MaxClipper/network/members)

## 100% Free, Zero-API Local AI Video Clipper — Turn YouTube videos into viral 9:16 shorts automatically.

## Why MaxClipper v17.0.0?

MaxClipper v17.0.0 exists to eliminate the barrier of expensive monthly SaaS fees and paid OpenAI/Anthropic API keys. Students, indie creators, and developers worldwide can now run automated viral clipping **100% locally** on their own machines — no subscriptions, no API keys, no data leaving their computer.

| Feature | MaxClipper v17.0.0 (Free) | Paid SaaS |
|---------|-------------------|------------|
| **Cost** | ✅ One-time, free, unlimited | ❌ Monthly subscription required |
| **API Keys** | ✅ Zero paid APIs required | ❌ OpenAI/Anthropic/Google keys needed |
| **Privacy** | ✅ 100% local execution | ❌ Cloud processing, data sent externally |
| **Hardware** | ✅ Runs on weak PCs (no GPU needed) | ❌ Requires GPU for AI features |
| **Watermark** | ✅ No watermark ever | ❌ Branded watermarks |
| **Installation** | ✅ One-command on Linux/macOS/Windows | ❌ Manual FFmpeg/config setup |

## Key Features

- **Automated video downloading** — yt-dlp with fallback client ladders extracts metadata and sections
- **Local audio/scene viral hook detection** — 100% offline heuristic engine scores hooks, emotional keywords, speech velocity, and length optimization
- **Smart 9:16 face-tracking & split-screen cropping** — FFmpeg filter graph with boxblur background, eq adjustments, and centered foreground; dynamic smart cropping
- **Dynamic beat-synced/karaoke captions** — Full ASS kinetic caption pipeline with per-word karaoke highlighting, dual-font styling, and profanity masking
- **Hardware-accelerated FFmpeg rendering** — libx264 software encoding or NVENC/QSV/VAAPI/AMF hardware encoders; preset veryfast / ultrafast on weak CPUs
- **Section-only downloads** — Download only the needed video ranges; never download full videos unnecessarily
- **Resilient pipeline** — Self-healing engine detects and works around failures automatically

## Architecture / How It Works

```text
┌─────────────────────────────────────────────────────────────────┐
│                    INPUT: YouTube URL      https://youtu.be/oic8wlR2d60                    │
└─────────────────────┬─────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│  1. Metadata Fetch (yt-dlp, no download)                       │
│     - Title, duration, thumbnail, caption tracks               │
│     - Fallback player-client ladders for YouTube blocking      │
└─────────────────────┬─────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. Audio Analysis (optional Whisper STT) or YouTube captions  │
│     - Faster-whisper or openai-whisper with int8 quantization  │
│     - Or json3 YouTube captions (deterministic, no API key)    │
└─────────────────────┬─────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. Viral Hook Detection (heuristic engine)                     │
│     - Hook score: viral trigger patterns, question/exclamation │
│     - Emotional keyword density, speech WPM, length optimization│
│     - Top N clips scored & deduplicated (non-maximum suppression)│
└─────────────────────┬─────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│  4. FFmpeg Smart Cropping & Reframing                          │
│     - scale=1080:1920 + force_original_aspect_ratio=increase   │
│     - crop=1080:1920 + boxblur=24:6 + eq brightness           │
│     - Overlay foreground centered at (W-w)/2:(H-h)/2            │
│     - Hardware encoder: nvenc/qsv/vaapi/amf or libx264         │
└─────────────────────┬─────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│  5. ASS Kinetic Caption Rendering                              │
│     - Marker stripping, stutter collapsing, monotonic timing   │
│     - group_words (3-4 words per batch, pause threshold)       │
│     - generate_ass_events with \\k karaoke tags, \\fscx/scale   │
│     - Dual-font: primary (lead-in) + accent (impact)           │
└─────────────────────┬─────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│  6. FINAL OUTPUT: 9:16 vertical MP4 clip with burned captions   │
│     - libx264 / hardware encoder, crf 22, veryfast preset      │
│     - aac audio 160k, movflags +faststart                     │
│     - Thumbnail extracted at 1.5s timestamp                   │
└─────────────────────────────────────────────────────────────────┘

## Quick Start Installation

### 🐧 Linux / macOS (One-Command Install)

```bash
curl -fsSL https://raw.githubusercontent.com/4hmed1/MaxClipper/main/installers/install.sh | bash
```

The automatic installer does everything for you:
- Detects your OS and architecture
- Installs Python 3.10+ if needed
- Creates a isolated virtual environment
- Installs all Python dependencies from requirements.txt
- Downloads and sets up FFmpeg if not found (with checksum verification)
- Installs MaxClipper and adds it to PATH
- Runs a self-test to verify everything works
- Prints "Run: maxclipper" and opens the browser

### 🪟 Windows (One-Command PowerShell)

```powershell
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements; winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements; winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements; $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User"); $git = if (Get-Command git -ErrorAction SilentlyContinue) { "git" } else { "C:\Program Files\Git\bin\git.exe" }; $py = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" }; $s = [char]47; $u = "https:${s}${s}github.com${s}4hmed1${s}MaxClipper.git"; if (Test-Path MaxClipper) { Remove-Item -Recurse -Force MaxClipper }; & $git clone $u; cd MaxClipper; & $py -m pip install --upgrade pip; if (Test-Path requirements.txt) { & $py -m pip install -r requirements.txt }; & $py -m pip install -e .; & $py -m
```

Or use the winget-based install:

```powershell
# Install prerequisites
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements

# Clone and install MaxClipper
git clone https://github.com/4hmed1/MaxClipper.git
cd MaxClipper
python -m venv venv
.\venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

# Start MaxClipper
maxclipper
```

## Prerequisites & System Requirements

### FFmpeg (Required)
MaxClipper requires FFmpeg for all video processing (scaling, cropping, subtitle burning, audio extraction).

- **Ubuntu/Debian**: `sudo apt install ffmpeg`
- **macOS**: `brew install ffmpeg`
- **Windows**: Download static build from https://ffmpeg.org/download.html#windows and add `bin/` to PATH, or use winget: `winget install -e --id Gyan.FFmpeg`

### Python 3.10+
MaxClipper runs on Python 3.10 or newer.

### Disk Space
- 2 GB+ free space recommended
- Output files depend on number and length of clips created

## Project Structure

```
MaxClipper/
├─ app/                    # FastAPI web application
│  ├─ main.py             # API routes & pipeline worker
│  ├─ config.py           # Directories, defaults, env overrides
│  ├─ downloader.py       # YouTube download orchestration
│  ├─ transcriber.py      # Audio extraction + Whisper STT
│  ├─ video_engine.py     # FFmpeg render_clip entry point
│  ├─ clip_editor.py      # Clip adjustment & re-export
│  ├─ viral_detector.py   # Viral moment heuristic + Gemini/Ollama
│  ├─ captions/           # ASS kinetic caption generation
│  ├─ styles/             # Caption style definitions
│  └─ brand.py            # Brand constants
├─ maxclipper/             # Package entry point
│  ├─ cli.py              # CLI commands (server, doctor, update, etc.)
│  ├─ core/               # Core pipeline modules
│  │  ├─ video_engine.py  # FFmpeg clip rendering
│  │  ├─ transcriber.py   # Whisper/Tiny STT
│  │  ├─ viral_detector.py # Heuristic viral scoring
│  │  ├─ nlp.py           # Hook sentence scoring
│  │  └─ selection.py     # Clip selection & headline generation
│  ├─ ingest/             # YouTube downloader module
│  │  └─ downloader.py
│  ├─ resilience/         # Error handling & retries
│  └─ security/           # Input validation
├─ outputs/                # Runtime data (downloaded clips, etc.)
├─ requirements.txt       # Python dependencies (clean, no bloat)
├─ pyproject.toml         # Package configuration, v17.0.0
├─ .gitignore             # Build artifacts & junk exclusions
├─ LICENSE                # MIT License, copyright 2026 Muhammad Ahmed (4hmed1)
└─ README.md              # This file
```

## Roadmap & Contributing

We love community involvement! PRs and issue reports are welcome.

### How to Contribute

1. **Fork** the repository and **create a branch** from `main`:
   ```bash
   git clone https://github.com/4hmed1/MaxClipper.git
   cd MaxClipper
   git checkout -b feature/your-feature-name
   ```

2. **Make targeted edits** — never rewrite a whole file unless it is under 80 lines.

3. **Run the tests** to verify your changes:
   ```bash
   python -m pytest tests/ -v
   ```

4. **Commit** with a clear message:
   ```bash
   git commit -m "feat(core): add new viral hook pattern" 
   # or
   git commit -m "fix(transcriber): handle edge case short audio"
   ```

5. **Push** and open a **Pull Request** on GitHub. Describe what you changed and why.

### Development Ground Rules

- No LLM or paid API in clip selection — selection must use deterministic algorithms
- No reverse-engineering of third-party software
- No fake numbers, no "AI" wording for the algorithms
- No decompiling or copying any other product

### What's New in v17.0.0

- ✅ **Version upgraded**: pyproject.toml now v17.0.0
- ✅ **Installers updated**: Linux `install.sh` and Windows `install.ps1` 
- ✅ **README.md rewritten**: v17.0.0 formatting, new install commands, architecture diagram
- ✅ **pyproject.toml**: Version 17.0.0, updated dependencies
- ✅ **requirements.txt**: Clean 13 dependencies aligned with pyproject.toml
- ✅ **.gitignore**: Optimized exclusions for venv, .venv, .env, outputs, logs, temp files
- ✅ **CONTRIBUTING.md**: Updated with clear fork/branch/test/PR workflow
- ✅ **CHANGELOG.md**: v17.0.0 release notes
- ✅ All branding normalized to "MaxClipper" (single name, no ClipForge references)

## MIT License

Copyright (c) 2026 Muhammad Ahmed (4hmed1)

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
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
