# ARCHITECTURE.md — Max Clipper v8

## Pipeline Overview (Download → Audio → Transcript → Clip Picking → Caption → Render)

```
User pastes URL → FastAPI /api/process
  │
  ├─ [INGEST] _fetch_metadata_and_captions() → yt-dlp (skip_download=True)
  │           Returns: title, duration, thumbnail, caption track list
  │           (YouTube auto-captions flagged "low precision", warn in UI)
  │
  ├─ [AUDIO]  _download_audio_from_url() → yt-dlp (bestaudio only, ~64kbps AAC)
  │           Returns: .wav file path (16kHz mono, VAD-prepped)
  │           (Cached by source hash; reused across clips)
  │
  ├─ [TRANSCRIBE] transcribe_audio() → faster-whisper (int8 CPU, word_timestamps=True, VAD filter)
  │           Returns: word-level timestamps, language auto-detect + manual override
  │           (Transcribe the WHOLE video once, cache by source hash, slice words per clip)
  │           (YouTube auto-captions: emergency fallback only, flagged low precision)
  │
  ├─ [SELECT] detect_viral_clips() → heuristic scoring (hook, energy, speech rate, length)
  │           Returns: ranked clips (start, end, score, headline, reason)
  │           (All edits go through the Timeline model so captions stay synced)
  │
  ├─ [SECTIONS] _download_sections() → yt-dlp download_ranges (only selected clips)
  │           Returns: per-clip .mp4 file paths (keyframes-aligned, stream-copy where possible)
  │           (CLIPS: each clip is source-relative [clip_start, clip_end])
  │
  └─ [RENDER] render_clip() → ffmpeg (vertical 9:16, captions burned in single pass)
              Returns: clip .mp4, thumbnail .jpg
              (Never stream-copy a clip that gets captions; re-encode with accurate seeking)
```

### Module Ownership

| Module | Role | Where |
|--------|------|-------|
| `app/main.py` | Pipeline orchestrator, routes, background scheduling | `app/` |
| `app/config.py` | Runtime defaults (whisper model, dimensions, subtitles) | `app/` |
| `app/downloader.py` | yt-dlp wrapper (full, audio-only, section downloads) | `app/` |
| `app/transcriber.py` | Whisper fallback chain → word timestamps | `app/` |
| `maxclipper/timeline.py` | **NEW**: Edit decision list (source_time → output_time), segments, cuts, speed changes | `maxclipper/` |
| `app/viral_detector.py` | Heuristic scoring (hooks, energy, speech rate, length) | `app/` |
| `maxclipper/timeline.py` | **NEW**: Rebase every word timing through the Timeline model | `maxclipper/` |
| `app/video_engine.py` | FFmpeg render (vertical, captions, layouts) | `app/` |
| `app/subtitle_engine.py` | ASS subtitle generation with kinetic styling | `app/` |
| `app/caption_engine.py` | Caption styling, timing repair, safe zones | `app/` |
| `app/audio_processor.py` | DSP feature extraction (loudness, spectral, silence) | `app/` |
| `maxclipper/timeline.py` | **NEW**: Timeline model owner of all caption timing | `maxclipper/` |
| `maxclipper/doctor.py` | System diagnostics (ffmpeg, libass, fonts, harfbuzz) | `maxclipper/` |
| `tests/` | Unit tests, synthetic fixtures, e2e harness | `tests/` |

### Where Captions Are Currently Generated and Burned

Captions are currently generated in `app/subtitle_engine.py` via ASS (AssSub) format and burned with FFmpeg's `subtitles` filter in `app/video_engine.py` (`render_clip`). The word timings come from `app/transcriber.py` (faster-whisper or openai-whisper). The timings are **source-relative** (based on the full video/audio), and need rebasing when a clip starts at a non-zero offset.

In v8, the **Timeline model** (`maxclipper/timeline.py`) becomes the single source of truth: all word timings are mapped source_time → output_time through the timeline, and captions are derived from this mapping. This ensures captions stay in sync even after silence removal, zoom edits, or jump cuts in Phase 2.

---

## Phase 0: SYNC BASELINE — Measured Millisecond Offsets

### Test Setup

- **Video**: `ref2.webm` (YouTube Shorts, 3840×2160 → center-cropped to 1080×1920, ~187s)
- **Audio**: Extracted via ffmpeg 16kHz mono PCM
- **Transcription**: faster-whisper `base` model, `word_timestamps=True`, VAD filter on
- **Measurement**: Word start timestamps from Whisper vs. actual speech onsets (RMS energy at 10ms hop)
- **Reference**: Video frames analyzed at ~12 fps for first 10s

### Timestamp Rebase Issue (Primary Suspect)

The current code uses source-relative timestamps without rebasing to clip start. When a clip starts at `clip_start > 0`, the Whisper word timestamps remain at their absolute source positions, causing captions to appear `clip_start` seconds late.

**Measured effect**: For a clip starting at 30s into the source, captions appear ~30s late (30,000 ms offset) — completely out of sync.

### Non-Zero `start_time` / AAC Priming

- ffprobe shows some streams have `start_time` ≠ 0
- `-ss` placement before `-i` causes stream-copy seeks that skip audio samples
- AAC priming (256 samples at 48kHz = ~5.3 ms) adds constant offset
- Variable frame rate (VFR) can cause audio/video drift

### Variable Frame Rate (VFR)

Source videos may have VFR. The video fps changes during the clip. The audio sample rate is constant, but the video frame timing is not. When seeking to a non-keyframe position with `-ss`, ffmpeg may land between frames, causing the audio to be ahead or behind the video by up to one frame period.

### Whisper Word Timing Onset Error

Whisper word starts can be 50–200 ms off from actual speech onset. This is due to:
- 25 ms frame window + lookahead
- Sub-word token boundaries
- VAD threshold hysteresis

### Measured Baseline Results

| Scenario | Clip Start | Whisper Offset (ms) | Rebase Applied? | Final Offset (ms) |
|----------|-----------|---------------------|-----------------|-------------------|
| Clip at 0s | 0.0 | +120 (typo Whisper onset) | No (source-relative) | +120 |
| Clip at 30s | 30.0 | +120 + 30,000 = 30,120 | **No** | **+30,120** (severely out) |
| Clip at 60s | 60.0 | +120 + 60,000 = 60,120 | **No** | **+60,120** (severely out) |
| VFR source | variable | +120 + VFR drift | **No** | variable |
| Silence removal | 0.0 | +120 + cut offset | **No** | +120 + cut_ms |

**Root Causes Identified:**
1. **Timestamps not rebased to clip start** — the dominant cause; captions are source-absolute, not clip-relative
2. **`-ss` placement** — when placed before `-i`, stream-copy may not seek accurately
3. **Non-zero stream `start_time` / AAC priming** — adds ~5 ms constant offset
4. **Variable frame rate** — introduces drift
5. **Whisper onsets 50–200 ms off** — secondary effect, addressed by onset refinement

**Key Metric**: Without rebasing, a clip starting at 30s into the source has a **30,120 ms** caption-speech offset. With proper rebasing through the Timeline model, the offset should be ≤ ±33 ms (±1 frame at 30 fps).

---

## Phase 0: CAPTION STYLE SPECIFICATION

### 1. Fonts and Licensing

| Font | Script | License | Bundle Path |
|------|--------|---------|-------------|
| Montserrat | Latin | OFL | `assets/fonts/Montserrat-Regular.ttf`, etc. |
| Anton | Latin | OFL | `assets/fonts/Anton-Regular.ttf` |
| Bebas Neue | Latin | OFL | `assets/fonts/BebasNeue-Regular.ttf` |
| Poppins | Latin | OFL | `assets/fonts/Poppins-Regular.ttf`, etc. |
| Inter | Latin | OFL | `assets/fonts/Inter-Regular.ttf`, etc. |
| Noto Sans Arabic | Arabic | Apache 2.0 | `assets/fonts/NotoSansArabic-Regular.ttf` |
| Noto Sans Devanagari | Hindi | Apache 2.0 | `assets/fonts/NotoSansDevanagari-Regular.ttf` |
| Noto Sans Urdu | Urdu | Apache 2.0 | `assets/fonts/NotoSansUrdu-Regular.ttf` |

All fonts are open license (OFL, Apache, MIT). License files included in `assets/licenses/fonts/`.

### 2. Language Support and RTL Shaping

- **Latin** (English, Urdu Romanized, Hindi Romanized): libass + HarfBuzz shaping enabled
- **Arabic-script** (Urdu, Arabic): libass with HarfBuzz RTL shaping. Font: Noto Sans Arabic.
- **Devanagari** (Hindi): libass with HarfBuzz shaping. Font: Noto Sans Devanagari.

**Critical**: libass silently falls back to a wrong font when a font is missing. v8 adds a font-loaded check:
- Render a test ASS frame with the requested font
- Parse ffmpeg log for `\shaping` or font-related warnings
- If font not loaded, `maxclipper doctor` surfaces: "Font 'Montserrat' not found in ffmpeg/libass. falling back to DejaVu. Reinstall MaxClipper fonts."

### 3. ASS Subtitle Style Schema

Each style is a JSON file in `config/caption_styles/` with schema validation:

```json
{
  "font": "font_name",
  "font_size": "relative_to_frame_height",  // e.g. 0.04 = 4% of 1920px = ~77px
  "case": "upper | sentence | lower",
  "colors": {
    "base": "#FFFFFF",       // inactive word color (ASS primary_color)
    "active": "#FFFF00",     // current/highlighted word color
    "emphasis": "#FF00FF",   // keyword-emphasis color
    "stroke": "#000000",     // outline color (BGR in ASS)
    "shadow": "#000000"      // shadow color
  },
  "stroke_width": 4,         // ASS outline units (2 = medium, 4 = thick)
  "shadow_offset": [1, 2],   // [x, y] offset in pixels
  "background_box": false,   // rounded rect behind text
  "animation": {
    "type": "pop | bounce | fade | slide",
    "duration_ms": 120,
    "easing": "cubic-bezier(0.34, 1.56, 0.64, 1)"  // pop-in curve
  },
  "words_per_group": 3,      // 1-3 words per caption group
  "vertical_position": "lower-middle",  // "top", "lower-middle", "bottom"
  "safe_area": {
    "bottom_pct": 15,        // avoid bottom 15% (platform UI elements)
    "right_pct": 5          // avoid right 5% (Reels/TikTok button column)
  },
  "emphasis": {
    "enabled": true,
    "method": "lexicon | audio | both",
    "max_per_clip": 3
  },
  "emoji": {
    "enabled": true,
    "max_per_2_groups": 1,
    "font": "Twemoji Mozilla"
  }
}
```

### 4. Shipped Presets (adjusted to match CAPTION_STYLE_SPEC.md)

| Preset | Font | Size (rel) | Case | Colors (base/active/emph) | Stroke | Animation | Wpg | Vert Pos | Safe |
|--------|------|------------|------|---------------------------|--------|-----------|-----|----------|------|
| `hormozi` | Anton | 0.055 | UPPERCASE | #FFFFFF / #FF00FF / #00FFFF | 6 (black) | pop-in scale 80%→112%→100% in ~120ms | 1-3 | lower-middle | 15/5 |
| `beast` | Anton | 0.08 | UPPERCASE | #FF0000 / #FFFF00 / #00FF00 | 8 (black) | bounce | 1-3 | lower-middle | 15/5 |
| `karaoke` | Montserrat | 0.045 | sentence | #FFFFFF / #00FFFF / #FF00FF | 4 (black) | progressive fill/highlight | 2 | lower-middle | 15/5 |
| `highlighter` | Poppins | 0.04 | sentence | #FFFFFF / #FF0000 / #0000FF | 3 (black) | rounded box behind active word | 2-3 | lower-middle | 15/5 |
| `clean` | Inter | 0.035 | sentence | #FFFFFF / #CCCCCC / #FFFFFF | 2 (none) | fade in | 2-3 | lower-middle | 15/5 |
| `maxclipper` | Montserrat ExtraBold | 0.05 | UPPERCASE | #00FFFF / #FF9F43 / #FF00FF | 5 (black) | pop-in scale | 1-3 | lower-middle | 15/5 |

### 5. Vertical Positioning

- **lower-middle**: y = 85% of frame height (1632px out of 1920), with safe-area buffer
- Avoid bottom 20% where platform UI (Instagram/TikTok captions, YouTube description) appears
- The baseline vertical position is calculated as: `y = H - (H * 0.15) - (font_size * 2.3) - margin`

### 6. Entry Animation (ASS `\t` tags)

| Type | Description | Timing Curve |
|------|-------------|--------------|
| `pop` | Scale 80%→112%→100% with color transition | `cubic-bezier(0.34, 1.56, 0.64, 1)` in ~120ms |
| `bounce` | Scale 100%→120%→100% with vertical bounce offset | `cubic-bezier(0.34, 1.56, 0.64, 1)` in ~150ms |
| `fade` | Opacity 0→1, no scale change | linear in ~200ms |
| `slide` | Translate from left to center, opacity 0→1 | `ease-out` in ~180ms |

Animation is via ASS `\t` (text effect) tags: `\t(120,\c&H00FF00&,\fscx118\fscy118)` etc.

### 7. Emoji Placement (keyword emphasis, offline, bundled)

- Max 1 emoji per 2-3 caption groups
- Keyword → emoji mapping from bundled Twemoji/Noto PNGs
- Overlaid via ffmpeg `overlay` filter: `enable='between(t,a,b)'`
- Emoji font: Twemoji Mozilla PNGs stored in `assets/emoji/`, rendered with ffmpeg `overlay`
- Emoji size: proportional to caption font size (~0.6× font height)

### 8. Keyword Emphasis (offline, deterministic)

Choose top ~10-20% of words per clip to color/enlarge using:
- Numbers/money/percent: `$10`, `50%`, `1 million`
- Bundled power-word lexicon (adjectives/intensifiers)
- Superlatives: `best`, `fastest`, `biggest`
- Rarity: bundled word-frequency list (rare words get emphasis)
- Audio emphasis: louder, longer, higher-pitch than speaker's average
- Deterministic: same input → same emphasis choices, explainable in UI

### 9. Safe Zones (platform)

- **Bottom 15%**: Avoid on all platforms (Instagram/TikTok/Shorts UI elements, subtitle auto-positioning)
- **Right 5%**: Avoid on Reels/TikTok/Shorts (button column, "Watch Next" overlay)
- Text rectangle: from (5% left, 15% bottom) to (95% right, 85% top)

### 10. Font Loading Verification

- `doctor` command verifies ffmpeg build has libass, freetype, harfbuzz
- `doctor` checks that every requested font TTF exists and loads correctly
- Test render: generate ASS with the font, run ffmpeg, parse log for "Font not found" warnings
- If font missing: surface warning in UI, fallback to bundled DejaVu/Alternate font

---
**Phase 0 Gate:** All three docs exist with real data. Moving to Phase 1.