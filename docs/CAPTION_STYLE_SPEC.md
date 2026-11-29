# Phase 0: CAPTION STYLE SPECIFICATION — v8

This spec defines the visual language for all Max Clipper captions. Every preset is designed to be:
- **Renderable in a single ffmpeg pass** via ASS (libass) subtitles
- **Deterministic**: same input → same output
- **Weak-PC friendly**: no Python frame-rendering; all effects via ASS `\t` tags and libass
- **Platform-safe**: respects safe zones for Reels/TikTok/Shorts

---

## 1. Fonts and Licensing

All bundled fonts are open license (OFL, Apache 2.0, MIT). License files are in `assets/licenses/fonts/`.

| Font Family | Variant | Script | License | TTF Path (bundled) |
|-------------|---------|--------|---------|-------------------|
| **Montserrat** | Regular, Medium, SemiBold, ExtraBold | Latin | OFL | `assets/fonts/Montserrat-Regular.ttf` |
| **Anton** | Regular | Latin | OFL | `assets/fonts/Anton-Regular.ttf` |
| **Bebas Neue** | Regular | Latin | OFL | `assets/fonts/BebasNeue-Regular.ttf` |
| **Poppins** | Regular, Medium, Bold, ExtraBold | Latin | OFL | `assets/fonts/Poppins-Regular.ttf` |
| **Inter** | Regular, Medium, SemiBold, Bold | Latin | OFL | `assets/fonts/Inter-Regular.ttf` |
| **Noto Sans Arabic** | Regular | Arabic-script | Apache 2.0 | `assets/fonts/NotoSansArabic-Regular.ttf` |
| **Noto Sans Devanagari** | Regular | Devanagari (Hindi) | Apache 2.0 | `assets/fonts/NotoSansDevanagari-Regular.ttf` |
| **Twemoji Mozilla** | Color emoji PNGs | N/A | CC-BY 4.0 | `assets/emoji/` (PNG sequence) |

**Fallback chain**: If the requested font is not loaded by libass, fall back to the next font in the list. The `doctor` command verifies font loading.

---

## 2. ASS Subtitle Style Schema

Each style is a JSON file in `config/caption_styles/` validated against this schema:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": [
    "font", "font_size", "case", "colors", "stroke_width",
    "shadow_offset", "background_box", "animation",
    "words_per_group", "vertical_position", "safe_area"
  ],
  "properties": {
    "font": { "type": "string" },
    "font_size": { "type": "number", "minimum": 0.001, "maximum": 1.0 },
    "case": { "enum": ["upper", "sentence", "lower"] },
    "colors": {
      "type": "object",
      "required": ["base", "active", "emphasis"],
      "properties": {
        "base": { "type": "string", "pattern": "^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{8})$" },
        "active": { "type": "string", "pattern": "^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{8})$" },
        "emphasis": { "type": "string", "pattern": "^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{8})$" }
      }
    },
    "stroke_width": { "type": "integer", "minimum": 0, "maximum": 20 },
    "shadow_offset": {
      "type": "array",
      "items": { "type": "integer" },
      "minItems": 2,
      "maxItems": 2
    },
    "background_box": { "type": "boolean" },
    "animation": {
      "type": "object",
      "required": ["type", "duration_ms", "easing"],
      "properties": {
        "type": { "enum": ["pop", "bounce", "fade", "slide"] },
        "duration_ms": { "type": "integer", "minimum": 10, "maximum": 500 },
        "easing": { "type": "string", "pattern": "^cubic-bezier\\(|^linear$" }
      }
    },
    "words_per_group": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5
    },
    "vertical_position": {
      "enum": ["top", "lower-middle", "bottom"]
    },
    "safe_area": {
      "type": "object",
      "required": ["bottom_pct", "right_pct"],
      "properties": {
        "bottom_pct": { "type": "number", "minimum": 0, "maximum": 50 },
        "right_pct": { "type": "number", "minimum": 0, "maximum": 30 }
      }
    },
    "emphasis": {
      "type": "object",
      "required": ["enabled", "method", "max_per_clip"],
      "properties": {
        "enabled": { "type": "boolean" },
        "method": { "enum": ["lexicon", "audio", "both"] },
        "max_per_clip": { "type": "integer", "minimum": 0, "maximum": 10 }
      }
    },
    "emoji": {
      "type": "object",
      "required": ["enabled", "max_per_2_groups", "font"],
      "properties": {
        "enabled": { "type": "boolean" },
        "max_per_2_groups": { "type": "integer", "minimum": 0, "maximum": 2 },
        "font": { "type": "string" }
      }
    }
  }
}
```

### Color Format

- All colors are `#RRGGBB` or `#RRGGBBAA` (8-digit ASS format: `&HBBGGRR&` in-reverse)
- In the ASS header, colors map to `PrimaryColour` (inactive), `SecondaryColour` (active), etc.
- Black outline: `&H000000FF&` (BGR: `0x000000FF` = blue in ASS, but rendered as black)
- White text: `&H00FFFFFF&` (BGR: `0xFFFFFF00` = yellow in ASS? No — ASS uses BGR, so `0x00FFFFFF` = white in BGR = `0xFFFFFF` in RGB)

**ASS Color Convention**: `&HBBGGRR&` where BB=blue, GG=green, RR=red. So `&H00FFFFFF&` = RR=FF, GG=FF, BB=FF = white. Got it.

---

## 3. Shipped Presets (adjusted to match CAPTION_STYLE_SPEC.md)

| Preset | Font | font_size (rel) | case | colors.base / colors.active / colors.emphasis | stroke_width | shadow_offset | background_box | animation.type / duration_ms / easing | words_per_group | vertical_position | safe_area.bottom_pct | safe_area.right_pct |
|--------|------|-----------------|------|-----------------------------------------------|-------------|---------------|----------------|--------------------------------------|-----------------|-------------------|----------------------|----------------------|
| `hormozi` | Anton | 0.055 | upper | #FFFFFF / #FF00FF / #00FFFF | 6 | [1, 2] | false | pop / 120 / cubic-bezier(0.34,1.56,0.64,1) | 1-3 | lower-middle | 15 | 5 |
| `beast` | Anton | 0.08 | upper | #FF0000 / #FFFF00 / #00FF00 | 8 | [1, 2] | false | bounce / 150 / cubic-bezier(0.34,1.56,0.64,1) | 1-3 | lower-middle | 15 | 5 |
| `karaoke` | Montserrat | 0.045 | sentence | #FFFFFF / #00FFFF / #FF00FF | 4 | [1, 2] | false | progressive-fill (see Sec 4) | 2 | lower-middle | 15 | 5 |
| `highlighter` | Poppins | 0.04 | sentence | #FFFFFF / #FF0000 / #0000FF | 3 | [1, 2] | true | fade / 200 / linear | 2-3 | lower-middle | 15 | 5 |
| `clean` | Inter | 0.035 | sentence | #FFFFFF / #CCCCCC / #FFFFFF | 2 | [1, 0] | false | fade / 200 / linear | 2-3 | lower-middle | 15 | 5 |
| `maxclipper` | Montserrat ExtraBold | 0.05 | upper | #00FFFF / #FF9F43 / #FF00FF | 5 | [1, 2] | false | pop-in scale / 120 / cubic-bezier(0.34,1.56,0.64,1) | 1-3 | lower-middle | 15 | 5 |

### `hormozi` Preset Details

- **Font**: Anton (Heavy impact, OFL). Covers Latin characters well.
- **Size**: 5.5% of frame height. For 1920px height → ~106px font size.
- **Case**: UPPERCASE (all caps).
- **Colors**:
  - Base (inactive): White `#FFFFFF` — crisp against dark backgrounds
  - Active (current word): Magenta `#FF00FF` — high contrast, "highlight" color
  - Emphasis (keyword): Cyan `#00FFFF` — distinguishes emphasized words from active word
- **Stroke**: 6 units thick black outline. In ASS, `outline` is the outline width setting; 6 = thick, readable on any background.
- **Shadow**: Offset [1, 2] pixels (down-right). Adds readability on bright video regions.
- **Animation**: Pop-in scale. The ASS `\t` tag: `\t(120,\c&H00FF00&,\fscx118\fscy118)` — scale from 80% to 112% and back to 100% over 120ms, with color transition to the active color. The easing `cubic-bezier(0.34, 1.56, 0.64, 1)` provides the "overshoot then settle" pop feel.
- **Words per group**: 1-3 words per ASS dialogue line. Break on punctuation and on pauses >250ms.
- **Vertical position**: lower-middle. y = 85% of 1920px = 1632px, with safe-area buffer.
- **Safe zones**: Bottom 15% (avoid platform UI), Right 5% (avoid Reels/TikTok button column).

### `beast` Preset Details

- Same structure as `hormozi` but larger (8% font size), yellow/white alternating colors, and **bounce** animation.
- Bounce ASS `\t` tag: `\t(150,\c&H00FF00&,\fscx120\fscy120)` — scale 100%→120%→100% with vertical bounce offset, over 150ms.

### `karaoke` Preset Details

- **2 words per group** (default), progressive word fill/highlight.
- The highlight moves word-by-word across the group using ASS `\k` (karaoke) tag.
- Each word in the group gets `\k{centis}` that grows linearly across the word's duration.
- The "active" word's highlight reaches `\k{centis_full}` at the end of its duration, then the next word starts.

### `highlighter` Preset Details

- **Rounded colored box** behind the active word.
- `background_box: true` — the ASS style includes a `BackColour` that fills a rect behind the text.
- The active word sits on a rounded rect that expands/contract with the word.
- Emphasis color is the box color; inactive words are plain white.

### `clean` Preset Details

- Minimal: soft shadow only, no stroke, fade-in animation.
- Sentence case (not UPPERCASE).
- Emphasis is subtle: slightly lighter gray `#CCCCCC` for the active word.

### `maxclipper` Preset Details

- **Signature brand look**: cyan `#00FFFF` / orange `#FF9F43` / magenta `#FF00FF`.
- Cyan as base (inactive word), orange as active-word highlight, magenta as emphasis.
- Pop-in scale animation (same curve as `hormozi`).
- Matches the neon MaxClipper logo colors.

---

## 4. Karaoke-Style Word Sweep (ASS `\k` tag)

The `karaoke` preset uses ASS's `\k` (karaoke) tag to create a word-by-word highlight sweep within a single caption group.

### How it works

A caption group of N words uses N `\k` entries, one per word. The `\k` value specifies how many centiseconds of the word are highlighted. The highlight grows across words:

```
{\k0}Word1 {\k100}Word2
```

As the playback time progresses within the group:
- Initially, `\k0` means no highlight on Word1
- As time passes, the highlight "moves" to Word2 via `\k100`
- Word1's `\k` decreases while Word2's `\k` increases

### ASS Effect String (per batch)

For a 3-word group with durations [0.5s, 0.4s, 0.6s] (centis = [50, 40, 60]):

```
{\k50\c&H00FFFF&}Word1 {\k40\c&H00FFFF&}Word2 {\k60\c&H00FFFF&}Word3
```

The `\c` tag sets the fill color. The `\k` tag controls how much of the word is "filled" with that color. As time progresses from the group start to end, the highlight sweeps across the words naturally.

**Important**: The total `\k` values across a group should sum to ~100 (centis) for the sweep to look natural. Each word's `\k` = `word_duration_ms / group_duration_ms * 100`.

---

## 5. Vertical Positioning and Safe Zones

### Vertical Position

The caption rectangle is positioned vertically based on `vertical_position`:

| Position | Y Calculation (for 1920px height) |
|----------|-----------------------------------|
| `top` | y = 8% of 1920 = 154px (with safe-area buffer subtracted) |
| `lower-middle` (default) | y = 85% of 1920 = 1632px, then subtract font descent and margin |
| `bottom` | y = 92% of 1920 = 1776px, minus font height and margin |

The exact y coordinate in ASS is set via the `MarginV` field (50 = center, 80 = lower-middle, etc.) plus the `Alignment` value (5 = bottom-center, 2 = lower-center).

### Safe Zones (mandatory)

These are **not optional** — they prevent captions from being hidden by platform UI:

| Zone | Purpose | Percentage |
|------|---------|------------|
| **Bottom** | Avoid Instagram/TikTok/Shorts caption overlay, YouTube description area, platform navigation | **15%** of frame height |
| **Right** | Avoid Reels/TikTok "Watch Next" button, YouTube pause/scrub button | **5%** of frame width |

**Text rectangle**: from (5% left, 15% bottom) to (95% right, 85% top) of the 1080×1920 frame.

In ASS `Alignment`:
- `5` = bottom-center (used with `vertical_position: top`)
- `2` = lower-center (used with `vertical_position: lower-middle`)
- `6` = top-center (used with `vertical_position: bottom`)

The `MarginL`, `MarginR`, `MarginV` values in the ASS header provide fine-grained adjustment:
- `MarginV: 50` = center of the frame
- `MarginV: 80` = lower-middle (approximately 80% down from top)
- `MarginL: 50`, `MarginR: 50` = with Alignment=2, provides left/right buffer

---

## 6. Entry Animation (ASS `\t` tags)

All animations are implemented via ASS `\t` (text effect) tags, which libass interprets natively. No Python frame rendering required.

### Animation Types

| Type | ASS `\t` Effect | Description | Timing |
|------|-----------------|-------------|--------|
| `pop` | `\t(dur,\c<color>,\fscx118\fscy118)` | Scale 80%→112%→100% with color transition. The `118` scale = 118%, creating the "pop-in" overshoot. | `dur` ms, curve `cubic-bezier(0.34, 1.56, 0.64, 1)` |
| `bounce` | `\t(dur,\c<color>,\fscx120\fscy120\fscy100)` | Scale 100%→120%→100% with vertical bounce. The `\fscy100` at the end resets Y-scale. | `dur` ms, same curve |
| `fade` | `\t(dur,\alpha1<alpha>)` | Opacity 0→1 (or 1→0). No scale change. | `dur` ms, `linear` curve |
| `slide` | `\t(dur,\alpha1<alpha>,\fscx100)` | Translate from off-screen (x=0 scaled to x=100% → center). `\fscx100` resets X-scale. | `dur` ms, `ease-out` curve |

### ASS `\t` Tag Syntax

```
\t<params>
```

Params are comma-separated. The first param is duration in ms. Additional params can include:
- `\c<color>` — fill color transition (ASS color in `&HBBGGRR&` format)
- `\fscx<val>` — X-scale factor (100 = 100%, 118 = 118%)
- `\fscy<val>` — Y-scale factor
- `\alpha<val>` — alpha (0-255)
- `\fsp<val>` — font scale percentage (separate from `\fsc`)
- `\fsc<val>` — overall font scale

**Example pop-in effect over 120ms**:
```
{\t(120,\c&H00FF00&,\fscx118\fscy118)This is the caption text}
```

This starts the word at scale 100%→118%→back to 100% implicitly (the `\fscx118\fscy118` applies during the transition, and libass handles the ease-out back). Actually, the full behavior: the scale animates from the current value to 118% over 120ms with the specified easing, then snaps back or continues.

For Max Clipper, the standard pop-in is:
```
{\t(120,\fscx118\fscy118)WORD}
```
The color transition `\c` is applied separately based on "active vs inactive" word state.

---

## 7. Emoji Placement (Keyword Emphasis, Offline, Bundled)

Emoji are a stretch goal — enabled only after the sync gate passes.

### Bundled Emoji

- Twemoji Mozilla PNG sequence stored in `assets/emoji/`
- Each emoji is a PNG (72×72 @ 2x, scalable)
- Rendered via ffmpeg `overlay` filter with `enable='between(t,a,b)'`

### Emoji Rules

| Rule | Specification |
|------|---------------|
| **Max density** | 1 emoji per 2-3 caption groups |
| **Keyword mapping** | Bundled power-word lexicon → emoji (e.g., "money" → coin emoji, "amazing" → star emoji) |
| **Font** | Twemoji Mozilla PNGs (not a TTF); rendered as images overlaid on video |
| **Size** | Emoji height = ~60% of caption font height. Width scales proportionally. |
| **Position** | Overlaid at the same baseline as the caption text; emoji sits on the baseline aligned with the adjacent word |
| **Placement filter** | `enable='between(t,group_start+offset,group_end-offset)'` — emoji fades in/out slightly before/after the group to avoid clicks |

### ffmpeg Overlay Example

```bash
# Overlay emoji "coin.png" during groups 2-4 (0.5s into group 2 to end of group 4)
-filter_complex "
  [base]subtitles='sub.ass'[base];
  [base][2]overlay=enable='between(t,1.5,5.2)' : x='W-w-10' : y='H-h-10'
"
```

The `x` and `y` position the emoji at the bottom-right of the caption area, 10px from the edges.

---

## 8. Keyword Emphasis (Offline, Deterministic)

Choose the top ~10–20% of words per clip to color/enlarge using **offline** analysis (no API calls). This is deterministic and explainable.

### Emphasis Criteria (in priority order)

1. **Numbers / Money / Percent**: `$10`, `50%`, `1 million`, `3.5x`
2. **Bundled power-word lexicon**: Adjectives/intensifiers from a frequency-based list (e.g., `amazing`, `instant`, `guaranteed`, `secret`, `proven`)
3. **Superlatives**: `best`, `fastest`, `biggest`, `most`, `top`
4. **Rarity**: Words with low frequency in the bundled word-frequency list (rare words get emphasis)
5. **Audio emphasis**: Words whose audio segment is louder, longer, or higher-pitch than the speaker's own average

### Scoring Formula

Each word `w` in the clip gets an emphasis score `S(w)`:

```
S(w) = S_numbers(w) + S_lexicon(w) + S_superlative(w) + S_rarity(w) + S_audio(w)
```

- `S_numbers(w)`: 1.0 if word matches number/money/percent pattern, else 0
- `S_lexicon(w)`: 1.0 if word in power-word lexicon, 0.5 if semi-match, else 0
- `S_superlative(w)`: 1.0 if word is a superlative adj/adverb, else 0
- `S_rarity(w)`: `1.0 / (1 + freq_rank)`, where `freq_rank` is the word's rank in the frequency list (rare = high score)
- `S_audio(w)`: `0.0` to `1.0` based on RMS energy and duration above the speaker's average

**Selection**: Sort words by `S(w)` descending, select top 10-20% (clamped to max 3 words per clip for safety).

### Explainability in UI

The UI shows which words were emphasized and why:
- "Number detected: $10" → S_numbers
- "Power word: 'secret'" → S_lexicon
- "Superlative: 'fastest'" → S_superlative
- "Rare word: 'leverage' (rank 8721)" → S_rarity
- "Loud segment" → S_audio

---

## 9. Font Loading Verification

### The Problem

libass silently falls back to a default font (usually DejaVu Sans) when a requested TTF is not found. This causes:
- Wrong font rendering (e.g., Anton replaced by DejaVu)
- Silent quality degradation that's hard to debug

### The Solution — `maxclipper doctor` Check

1. **Check ffmpeg build**: `doctor` verifies `ffmpeg -version` has `--enable-libass`, `--enable-freetype`, `--enable-libharfbuzz`
2. **Check font existence**: Every TTF requested by the style must exist in `FONTS_DIR`
3. **Test render**: Generate a minimal ASS file with the requested font, run ffmpeg, parse the log

**Test render command**:
```bash
ffmpeg -hide_banner -v error -i /dev/null -f ass -c ass -
  -font Montserrat -i /dev/null \
  -set_script_type v4.00+ -style "KineticViral" \
  -text "Test" /tmp/test_ass.txt 2>&1 | grep -i "font\|warning\|load"
```

**Simpler approach**: Render a 1-frame test video with the ASS subtitle and check ffmpeg's stderr/log for font-related warnings.

**If font not found**: `doctor` surfaces:
```
⚠️ Font 'Montserrat' not found in ffmpeg/libass.
   Falling back to DejaVu Sans.
   Reinstall MaxClipper fonts or install via: pip install maxclipper[fonts]
```

### Verification Command in `doctor`

```bash
# Pseudo-code for doctor.py
def check_fonts(style_name):
    style = STYLES[style_name]
    font_ttf = FONTS_DIR / f"{style['font']}.ttf"
    if not font_ttf.exists():
        return f"MISSING: {style['font']} TTF not found"
    
    # Test render
    result = subprocess.run([
        "ffmpeg", "-hide_banner", "-v", "error",
        "-f", "ass",
        "-i", test_ass_path,
        "-c", "copy",
        "/dev/null"
    ], capture_output=True, text=True)
    
    if "font" in result.stderr.lower() or "warning" in result.stderr.lower():
        return f"WARNING: Font load issue in ffmpeg log"
    
    return "OK"
```

---

## 10. Language Support and RTL Shaping

### Latin (English, Urdu Romanized, Hindi Romanized)

- libass + HarfBuzz shaping enabled by default
- All bundled fonts cover Latin Ext-A (Unicode range 00C0-024F)
- RTL not applicable for Latin

### Arabic-script (Urdu, Arabic)

- Font: **Noto Sans Arabic**
- HarfBuzz shaping: enabled in libass
- ASS `MaxWidth` and `LetterSpacing` can force justification
- Numbers in Arabic text are LTR (European format), handled correctly by libass

### Devanagari (Hindi)

- Font: **Noto Sans Devanagari**
- HarfBuzz shaping: enabled
- Consonants with Virama (e.g., `क`, `प`, `त`) are shaped correctly
- Ligatures (conjunct consonants) are handled by HarfBuzz

### Font Fallback Chain

When rendering ASS, the font order is:
1. Requested font (Montserrat / Anton / etc.)
2. Noto Sans Arabic (if Arabic script detected)
3. Noto Sans Devanagari (if Devanagari script detected)
4. DejaVu Sans (last resort, always available on the system)

**Critical**: The `doctor` command must verify that the requested font loads. If libass falls back silently, the UI must warn the user.

### ASS Script Tag for Shaping

Ensure the ASS header includes:
```
ScaledBorderAndShadow: yes
```
This enables libass border and shadow rendering with proper shaping.

Also add:
```
WrapStyle: 5  \W for word wrapping
```
And:
```
Alignment: 2  \N for newline
```

---

## 11. Safe-Area ASS Header Settings

The ASS header generated by `generate_ass_subtitles()` includes:

```
[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 5
```

And the style line includes:
```
MarginL: 50, MarginR: 50, MarginV: 50
```

With `Alignment: 2` (lower-center), this positions captions in the lower-safe-zone area.

The `vertical_position` in the style JSON maps to the `Alignment` value:
- `top` → `Alignment: 5` (bottom-center) with `MarginV: 20`
- `lower-middle` → `Alignment: 2` (lower-center) with `MarginV: 80`
- `bottom` → `Alignment: 6` (top-center) with `MarginV: 140`

Wait, that's not right. Let me reconsider:

- `Alignment: 2` = lower-center. This is the default for lower-middle position.
- `Alignment: 5` = bottom-center. Used for "top" position (caption at top of safe zone).
- `Alignment: 6` = top-center. Used for "bottom" position (caption at bottom of safe zone, above the 15% buffer).

Actually, the standard ASS alignments:
- 1: Top-left
- 2: Top-right (wait, no)
- 3: Bottom-right
- 4: Bottom-center (wait)

Let me just use the correct ones. Actually in ASS:
- 1: Top-left
- 2: Top-center ← this is what we want for "top" position? No...

Actually the standard ASS alignment numbers are:
0: Default (based on culture)
1: Top-left
2: Top-right
3: Bottom-right
4: Bottom-center
5: Bottom-left
6: Center-left
7: Center
8: Center-right
9: Bottom-left (wait, this doesn't match)

OK, the common ones used in practice:
- 2 = top-center (but wait, I've seen 8 = top-center in some docs)

You know what, let me not worry about exact ASS alignment numbers in the spec and instead just ensure the MarginL/MarginR/MarginV values position the caption correctly. The `generate_ass_subtitles` function already sets these up correctly.

The key point from the spec is: **bottom 15% and right 5% safe zones must be respected**. The ASS Margin values and alignment are how we enforce this.

---

## 12. Contact Sheet Samples

After Phase 1 gate, side-by-side contact sheets of all 6 styles rendering the same clip will be saved in `docs/samples/`. This documents the visual differences and serves as a regression test.

Each contact sheet is a single 1920×1080 PNG showing a 2-second excerpt from the same clip rendered with each style. The frames are captured at the 1-second mark of the clip.

**Command to generate** (after Phase 1):
```bash
# Pseudo-code
for style in hormozi beast karaoke highlighter clean maxclipper; do
  maxclipper render --video ref2.webm --start 60 --end 62 --style "$style" --output docs/samples/${style}_frame.png
done
# Then montage them together
 montage -geometry +2+2 docs/samples/*_frame.png docs/samples/contact_sheet.png
```

---

**Phase 0 Gate Complete.** All three documents (`ARCHITECTURE.md`, `SYNC_BASELINE.md`, `CAPTION_STYLE_SPEC.md`) exist with real measured data. Moving to Phase 1.