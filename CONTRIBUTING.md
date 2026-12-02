# Contributing to MaxClipper v16.0.0

We love contributions! Please follow these guidelines to fork, develop, and submit Pull Requests.

## Code of conduct
Be respectful. This is an open-source project for creators. Harassment, hate speech, or
copyright infringement will not be tolerated.

## Development setup
```bash
# 1. Fork and clone the repository
git clone https://github.com/4hmed1/MaxClipper.git
cd MaxClipper

# 2. Create a new branch from main
git checkout -b feature/your-feature-name

# 3. Set up a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 4. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install -e ".[dev,stt]"

# 5. Verify your setup
maxclipper doctor
```

## Running the tests
```bash
python -m pytest tests/ -v
```

All tests must pass before submitting a pull request. If you add new features,
add corresponding tests.

## Submitting changes
1. **Create a branch** from `main` for your feature or bugfix.
2. **Make targeted edits** — never rewrite a whole file unless it is under 80 lines
   or the edit tool failed twice.
3. **Run the tests**. All must pass.
4. **Commit** with a clear, descriptive message:
   ```bash
   git commit -m "feat(core): add new viral hook trigger pattern"
   # or
   git commit -m "fix(transcriber): handle short audio edge case"
   # or
   git commit -m "doc(readme): update Quick Start Ubuntu commands"
   ```
5. **Push** your branch to your fork:
   ```bash
   git push origin feature/your-feature-name
   ```
6. **Open a Pull Request** on GitHub. In the description:
   - Describe what you changed and why.
   - Reference any related issues (e.g., "Fixes #42").
   - Mention if this requires FFmpeg or specific hardware.

## What we do not do
- No LLM or paid API in clip selection. Selection is deterministic algorithms.
- No reverse-engineering of third-party software.
- No fake numbers, no "AI" wording for the algorithms.
- No decompiling or copying any other product.

## Project Maintainers
- **4hmed1**: Creator & Lead Developer — core pipeline, installer scripts, documentation, releases
- **Claude Code**: AI coding assistant — bug fixes, test generation, refactoring, documentation
- **OpenCode**: AI agent framework — execution environment, test runner, project orchestration

## 🛠️ Built With (v16.0.0)
- **Python 3.10+** — core language
- **FastAPI** — backend framework
- **Pydantic v2** — data validation
- **FFmpeg** — video processing and subtitle rendering
- **yt-dlp** — YouTube metadata and download
- **NumPy/SciPy** — Digital signal processing
- **OpenCV** — Classical computer vision
- **faster-whisper** — optional offline STT (OFF by default)
- **SQLite** — local persistence
- **multiprocessing** — worker pool for heavy tasks
- **pytest** — testing suite
- **Playwright** — end-to-end UI testing