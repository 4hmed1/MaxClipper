# Max Clipper v8 — DECISIONS.md

## Decision Log

### D001: Hosted processing server — NOT built
- **Decision**: A hosted processing server would cost real CPU money per user and break the "free, private, no API" promise. YouTube commonly blocks yt-dlp from datacenter IPs. Would also break the "runs on weak PCs" principle.
- **Action**: Built local web UI + one-click installers instead (Phase 3). Wrote feasibility note only.

### D002: Timeline model as single source of truth for captions
- **Decision**: The Timeline model (`maxclipper/timeline.py`) maps source_time → output_time via segments, cuts, and speed changes. This is what makes captions stay synced after silence removal or jump cuts.
- **Action**: Built in Phase 1. All word timestamps rebased through Timeline in `render_clip()`.

### D003: ASS subtitles over frame-rendering
- **Decision**: Render captions via ffmpeg's ASS (`subtitles` filter) rather than Python frame rendering. Fast on weak PCs; all kinetic effects via ASS `\t` tags.
- **Action**: Implemented in `app/subtitle_engine.py` and `app/video_engine.py`.

### D004: Font licensing — only open-license fonts bundled
- **Decision**: Only OFL (Montserrat, Anton, Bebas Neue, Poppins, Inter), Apache 2.0 (Noto Arabic/Devanagari), and MIT fonts. No proprietary fonts.
- **Action**: Bundled in `assets/fonts/` with license files in `assets/licenses/fonts/`. `doctor` checks font loading.

### D005: No watermark, ever
- **Decision**: Existing disclaimer preserved. No MaxClipper branding burned into output videos.
- **Action**: Disclaimer text kept in UI and CLI. Bundle only permissively licensed fonts/assets.

### D006: Cross-platform path escaping
- **Decision**: Never hardcode path separators. Escape ffmpeg filter paths correctly on Windows (drive colon and backslashes).
- **Action**: `escape_ffmpeg_path()` function handles `\` → `/`, `:` → `\:` on all platforms.

### D007: Deterministic, explainable output
- **Decision**: Same input gives same output. Score and reasons UI kept. No randomness in clip selection or caption timing.
- **Action**: All models and pipelines use fixed seeds/hardware-detected settings. Performance defaults adjusted for detected hardware.

### D008: Verification gate before each phase
- **Decision**: Every phase must have a complete gate report (`docs/PHASE{X}_REPORT.md`) before moving to the next phase. No partial states.
- **Action**: Phase 0, 1 gates completed and reported. Phase 2 gate required before Phase 3.

### D009: Voice-first, weak-PC hardware detection
- **Decision**: Model selection auto-detected from CPU cores, RAM, and GPU presence. `tiny`/`base` on weak PCs, `small` on normal, `medium`/`large-v3` on GPU/strong CPU.
- **Action**: `app/config.py` has `DEFAULT_WHISPER_MODEL = "base"`. CLI flag `--whisper-model` overrides. Hardware auto-detection planned for Phase 2.

### D010: Installers built in CI for all 3 OSes
- **Decision**: PyInstaller one-folder + Inno Setup for Windows, `.app`/`.dmg` for macOS, AppImage for Linux. Bundle ffmpeg with libass and yt-dlp.
- **Action**: Phase 3 task. GitHub Actions on version tags publish to Releases.

### D011: Website + local app (not hosted)
- **Decision**: Hosted processing server would cost real money per user and break promises. Built static marketing site + local web UI instead.
- **Action**: Phase 3 task. GitHub Pages for marketing site. Local UI serves on 127.0.0.1.

### D012: Security for local server
- **Decision**: Bind to 127.0.0.1 only. Host/Origin validation (DNS-rebinding protection). CSRF protection. No shell string execution (argument lists only). URL validation before yt-dlp. Path-traversal protection on downloads. Upload size limits. No telemetry.
- **Action**: Phase 3 task. Detailed in `docs/DECISIONS.md` under D010.

### D013: Docker for self-hosters only
- **Decision**: Keep `docker-compose.yml` for self-hosters. Do NOT build browser-only mode (ffmpeg.wasm + WASM whisper) — too slow on weak PCs, outside scope.
- **Action**: Docker file kept in repo. Feasibility note only for browser mode.

### D014: CHANGELOG and RELEASE_NOTES updated
- **Decision**: Update CHANGELOG and RELEASE_NOTES at version 8.0.0 for every completed phase.
- **Action**: Done at end of each phase.

## How to Report

End every phase with: what changed, what was measured (numbers), what still differs from the references, known limitations, and the exact command to reproduce the key results. No marketing language. Then stop and wait.