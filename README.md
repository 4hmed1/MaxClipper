# Max Clipper

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![GitHub stars](https://img.shields.io/github/stars/4hmed1/MaxClipper?style=social)](https://github.com/4hmed1/MaxClipper/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/4hmed1/MaxClipper?style=social)](https://github.com/4hmed1/MaxClipper/network/members)

## Tagline
**100% free, zero-API local AI video clipper that turns YouTube links into viral short-form clips automatically.**

## Why Max Clipper Exists

Max Clipper was built to solve the biggest barrier creators face today: **expensive SaaS subscriptions and API keys** for turning long videos into vertical short-form clips.

| Feature | Max Clipper (Free) | Paid Tools |
|---------|-------------------|------------|
| **Cost** | ✅ Free, unlimited, no watermark | ❌ Subscription required |
| **Privacy** | ✅ 100% offline, nothing uploaded to cloud | ❌ Cloud processing, data sent externally |
| **API Keys** | ✅ Zero paid APIs required | ❌ OpenAI/Google/Azure keys needed |
| **Installation** | ✅ One-command on all platforms | ❌ Manual FFmpeg/config setup |
| **Hardware** | ✅ Runs on weak PCs (4th-gen i5, 8 GB RAM, no GPU) | ❌ Requires GPU for AI features |
| **Watermark** | ✅ No watermark ever | ❌ Branded watermarks |

> **Zero API fees, 100% local execution.** Creators and developers can automate viral short-form content without paying a cent in API costs or surrendering their data to third-party services.

## Core Features (All Powered by the Codebase)

- **Auto-downloading**: YouTube metadata and video sections downloaded via yt-dlp with fallback client ladders
- **Viral moment detection**: Heuristic engine scoring hooks, emotional keywords, speech velocity, and length optimization (100% offline)
- **9:16 smart cropping/speaker tracking**: FFmpeg filter graph with boxblur background, eq adjustments, and centered foreground
- **Dynamic captions/subtitles**: Full ASS kinetic caption pipeline with per-word karaoke highlighting, dual-font styling, and profanity masking
- **FFmpeg rendering**: Hardware-accelerated or software (libx264) rendering with configurable presets and CRF quality
- **Section-only downloads**: Download only the needed video ranges — never download full videos unnecessarily
- **Resilient pipeline**: Self-healing engine detects and works around failures automatically

## 🚀 Quick Start

### Prerequisites

**FFmpeg** must be on your system PATH:

- **Ubuntu/Debian**: `sudo apt install ffmpeg`
- **macOS**: `brew install ffmpeg`
- **Windows**: Download static build from https://ffmpeg.org/download.html#windows and add `bin/` to PATH

**Python 3.11+** is required.

### Installation

```bash
# Clone the repository
git clone https://github.com/4hmed1/MaxClipper.git
cd MaxClipper

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Install MaxClipper in editable mode
pip install -e .
```

### Run Max Clipper

```bash
maxclipper server
```

Open your browser to `http://localhost:3000` and paste any YouTube URL to start creating viral clips.

### Alternative: One-Command Install

```bash
curl -fsSL https://raw.githubusercontent.com/4hmed1/MaxClipper/main/installers/install.sh | bash
```

The installer automatically sets up a venv, adds `maxclipper` to PATH, and installs all dependencies including FFmpeg if not found.

## 📦 Project Structure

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
├─ maxclipper/            # Package entry point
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
├─ outputs/               # Runtime data (downloaded clips, etc.)
├─ requirements.txt       # Python dependencies
├─ pyproject.toml         # Package configuration
├─ .gitignore             # Build artifacts & junk exclusions
└─ README.md              # This file
```

## 🛠 Installation & Setup Details

### FFmpeg System Prerequisites

Max Clipper requires FFmpeg for all video processing (scaling, cropping, subtitle burning, audio extraction). Without FFmpeg, the application will not function.

- Ensure `ffmpeg` and `ffprobe` are on your PATH
- Run `maxclipper doctor` to verify your system configuration
- Hardware encoders (NVIDIA NVEND, Intel QuickSync) are optional — x264 software encoding works on all systems

### Virtual Environment Setup

Always use a virtual environment to avoid conflicts with system Python packages:

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

### Python Dependencies

Key dependencies (see `requirements.txt` for exact versions):

| Package | Purpose |
|---------|---------|
| fastapi | Web API framework |
| uvicorn | ASGI server |
| yt-dlp | YouTube metadata & download |
| python-multipart | Form parsing |
| aiofiles | Async file I/O |
| requests | HTTP client |
| pydantic | Data validation |
| numpy | DSP and signal processing |
| scipy | Scientific computing |
| librosa | Audio feature extraction |
| scenedetect | Scene boundary detection |
| opencv-python | Computer vision |
| ffmpeg-python | FFmpeg Python API |
| pyyaml | Configuration |
| platformdirs | Platform-specific data dirs |

### Development & Testing

```bash
# Install dev dependencies
pip install -e ".[dev,stt]"

# Run the diagnostic tool
maxclipper doctor

# Run tests
python -m pytest tests/ -v

# Update yt-dlp and MaxClipper
maxclipper update
```

## 🤝 Contributing

We love contributions! Please see the [CONTRIBUTING.md](CONTRIBUTING.md) file for detailed guidelines, but the short version:

1. **Fork** the repository and **create a branch** from `main`
2. **Make targeted edits** — never rewrite a whole file unless it is under 80 lines or the edit tool failed twice
3. **Run the tests**: `python -m pytest tests/ -v` — all must pass
4. **Commit** with a clear message: `fix(scope): description` or `feat(scope): new feature`
5. **Open a pull request**. Describe what you changed and why.

**Development Ground Rules:**

- No LLM or paid API in clip selection — selection must use deterministic algorithms
- No reverse-engineering of third-party software
- No fake numbers, no "AI" wording for the algorithms
- No decompiling or copying any other product

## 📜 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 Muhammad Ahmed (4hmed1)

---

*Max Clipper is an unofficial, independent tool. It is not affiliated with or endorsed by YouTube, Rockstar Games, Take-Two Interactive, or any other company. Users must have the rights to the videos they process and must follow platform terms of service.*