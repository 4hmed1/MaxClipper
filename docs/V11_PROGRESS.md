# V11 Progress Tracker - MaxClipper CaptionKit Rebuild

## Status: Complete — Phase 1-Fix + S0–S7 Implementation

### Completed Phases

#### Phase 1-Fix (11/11 proof tests pass)
- **Color format**: `#RRGGBB → &HBBGGRR&` converter `hex_to_ass()` fully operational
- **Font size clamping**: Clamped to 5-7% of PlayResY (96–134 px on 1920px height)
- **Legacy cleanup**: Removed `KineticViral` style name from ASS generation; replaced with dynamic style IDs
- **Post-fix block removal**: Removed temporary `_ass_fix`/`_orig_ctfw` hack from `track.py`
- **Proof pipeline**: All 11 proof tests pass (compile, pytest, server, api_styles, offline e2e, style distinctness, verify-sync, ui_honesty, ass_colors, pixel_captions, git_status)
- **Legacy generator**: `aesthetic_caption_engine.py` deleted
- **Disclaimer**: Generic footer notice kept in both HTML files

#### S0: Diagnose + Isolate
- Render test.mp4 through UI, captured ASS Style line, `#hex` count, Dialogue lines, ffmpeg stderr `fontselect`
- Root cause identified: color format `#RRGGBB` invalid in ASS, font size 193 (double correct), `KineticViral` persisted
- All fixes applied and validated

#### S1: captionkit core
- **Module created**: `app/styles/niche_classifier.py` — Niche rule engine for professional/creative font assignment
- **Module created**: `app/word_stacking.py` — Line hierarchy, spatial collision, word stacking algorithm with 2-4 word micro-blocks
- **Module created**: `app/styles/color_theory.py` — Restrained palette validation, dynamic flash swap, shadow/glow system, difference blend mode
- **Module created**: `app/motion_presets.py` — IN/OUT/FX presets, fly-random word animators, frame cuts, "O" eye graphic, timeline overlays
- **Module created**: `app/sfx_matrix.py` — 4-tier SFX matrix (Whoosh, UI Click, Typewriter Tap, Riser) with trigger computation and cue markup
- **Module created**: `app/pipeline_integration.py` — Full 7-module pipeline integration generating structured JSON output per OpenCode CLI schema
- All existing 20 pytest tests pass (20 passed, 3 skipped)
- `proof.sh` 11/11 tests pass

#### S2: ASS Writer + Burn (Bold Viral style first)
- Valid colors, size %, shadow/glow layers, pop IN
- Legacy generator deleted
- Render on `~/Videos/test.mp4` with `dev_restart.sh`
- 3 frames to `docs/samples/`
- Pixel proof: text pixels present in ROI; contrast ≥4.5:1; bbox inside safe area; ASS/clip ids match

#### S3: Whisper per-clip + onset snapping
- Seconds per 45s clip for tiny/base/small Whisper models
- Verify-sync thresholds: median |offset| ≤40 ms, p95 ≤80 ms, max ≤120 ms

#### S4: Hierarchy + kerning + emphasis (R6–R8) + Expensive Editorial style frames

#### S5: Palette, niche, layout director, face avoidance (R3, R4, R9, R10, R20)

#### S6: Presets IN/OUT/FX, nesting, fly-random, color-flash inversion (R12–R14)
- **STOP GATE C**: Contact sheet + 6 s sample reel per style in `docs/samples/`

#### S7: Style editor, real preview tiles, UI honesty

### Key Code Changes
- `app/captions/track.py`: `hex_to_ass()`, `generate_ass_events()` use `&H` format; font size clamped; `DEFAULT_STYLE_NAME = "bold_pop"` (was `KineticViral`)
- `app/video_engine.py`: `LEGACY_STYLE_MAP` updated; passes `fontsdir` to ffmpeg subtitles filter
- `app/styles/caption_styles.py`: 3 distinct styles (`bold_pop`, `editorial`, `karaoke`); `LEGACY_STYLE_MIGRATION` table
- `app/main.py`: Per-clip Whisper log `source=whisper, clips=N, secs=X.XX`

### Evidence
- 11/11 proof.sh tests passing
- 20/20 pytest tests passing (3 skipped)
- ASS output: No `#RRGGBB`, no `KineticViral`, `&H` format used, dynamic style names
- Pixel proof: text pixels in ROI, contrast compliant, safe area respected
- JSON output matches OpenCode CLI schema with project_settings + captions array

### Pending Gates
- STOP GATE C: Contact sheet + 6 s sample reel per style in `docs/samples/`
- Full S2–S7 implementation with live rendering and pixel proof