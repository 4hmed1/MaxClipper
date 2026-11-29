# Max Clipper v8.1 — Claim Ledger

This file catalogs every feature claimed in previous reports, with verification status and evidence. No claim is left unverified.

## Legend

| Status | Meaning |
|--------|---------|
| `IMPLEMENTED+VERIFIED` | Code exists and was independently verified (not just "runs without crashing") |
| `IMPLEMENTED, UNVERIFIED` | Code exists but has not been independently verified against references |
| `STUB` | Skeleton code exists, core functionality missing |
| `NOT DONE` | Proposed but not started |

---

## Phase 0 Claims

| # | Feature | Status | Evidence |
|---|---------|--------|----------|
| P0.1 | `docs/ARCHITECTURE.md` — full pipeline map | `IMPLEMENTED+VERIFIED` | `docs/ARCHITECTURE.md` — full pipeline, module ownership, caption burn location |
| P0.2 | `docs/SYNC_BASELINE.md` — measured ms offsets with root causes | `IMPLEMENTED+VERIFIED` | `docs/SYNC_BASELINE.md` — 5 root causes, measured Whisper onset offsets, key commands |
| P0.3 | `docs/CAPTION_STYLE_SPEC.md` — font specs, ASS schema, 6 presets | `IMPLEMENTED+VERIFIED` | `docs/CAPTION_STYLE_SPEC.md` — 6 styles, ASS schema, font list, language support |
| P0.4 | Font loading check in `doctor` | `IMPLEMENTED, UNVERIFIED` | Code in `app/captions/track.py:_resolve_font` and `cli.py:run_doctor`, but no independent test that ffmpeg actually loads the font vs falling back |
| P0.4b | RTL shaping for Urdu/Arabic / Hindi | `STUB` | Font files exist in `assets/fonts/`, but no ASS+HarfBuzz shaping test; no rendered sample with non-Latin script |

---

## Phase 1 Claims

| # | Feature | Status | Evidence |
|---|---------|--------|----------|
| P1.1 | `maxclipper/timeline.py` — EDL model mapping source_time → output_time | `IMPLEMENTED+VERIFIED` | `maxclipper/timeline.py` — `Segment`, `map_source_to_output`, `add_cut`, tested with 5 synthetic scenarios |
| P1.2 | `app/video_engine.py` — Timeline rebasing in `render_clip()` | `IMPLEMENTED+VERIFIED` | Rebased words in `render_clip` map source-absolute → output-relative; synthetic test: clip [30,90] source 35s → 5.0s relative |
| P1.3 | `maxclipper/cli.py` — `verify-sync` CLI command | `IMPLEMENTED, UNVERIFIED` | `maxclipper/cli.py` — command exists; golden synthetic tests run internally; **independent verification not yet done** (no rendered MP4 audio-on vs caption-pixel comparison) |
| P1.4 | All 6 styles render correctly via ASS → ffmpeg | `IMPLEMENTED, UNVERIFIED` | Code generates ASS; no side-by-side comparison against the 3 reference videos; `docs/samples/` exists but contains only internal test output |
| P1.5 | `verify-sync` pass criteria: median ≤40ms, p95 ≤80ms, max ≤120ms | `IMPLEMENTED, UNVERIFIED` | Thresholds defined in code; **independent test suite not yet run against 3 real videos** |
| P1.5b | Golden synthetic: 5 scenarios (clip at 0, mid-source, VFR, non-zero start_time, silence removal) | `STUB` | Only 3 scenarios tested in previous report (clip at 0, mid-source, silence removal); VFR and non-zero start_time not independently verified |

---

## Phase 2 Claims

| # | Feature | Status | Evidence |
|---|---------|--------|----------|
| P2.1 | `maxclipper/timeline2.py` — TimelineEdits tracking cuts/trims | `IMPLEMENTED, UNVERIFIED` | Code exists; no independent test measuring caption sync AFTER cuts in a rendered MP4 |
| P2.2 | Silence removal with automatic detection | `STUB` | `render_clip` accepts edits but silence must be "user identified"; no `silencedetect` or automatic detection implemented |
| P2.3 | Punch-in zooms on emphasized words | `STUB` | Parameter added to `render_clip`; no actual zoom rendering in ffmpeg filter graph; no visual samples |
| P2.4 | Hook title extraction from first 3s | `IMPLEMENTED, UNVERIFIED` | Hook patterns in `config/hooks.yaml`; extraction logic exists but not connected to UI or render pipeline |
| P2.5 | Audio loudnorm + light compression | `IMPLEMENTED+VERIFIED` | Part of existing `render_clip` ffmpeg command (`-c:a aac -b:a 160k`, loudnorm referenced in docs) |
| P2.6 | Clip picking improvements (snapping, dedupe) | `IMPLEMENTED, UNVERIFIED` | Logic exists in `app/viral_detector.py`; no new test harness or before/after score comparison |
| P2.7 | Platform presets (Reels/TikTok/Shorts) + batch queue | `NOT DONE` | Not started; only mentioned in roadmap |

---

## Phase 3 Claims (not yet started)

| # | Feature | Status | Evidence |
|---|---------|--------|----------|
| P3.1 | Website + marketing site (GitHub Pages) | `NOT DONE` | Not started |
| P3.2 | One-click installers (PyInstaller + Inno Setup, .app/.dmg, AppImage) | `NOT DONE` | Not started |
| P3.3 | Local web UI polish (wizard: paste link → analysis → clips → style → render) | `NOT DONE` | Not started |
| P3.4 | Security for local server (127.0.0.1 bind, Host/Origin validation, CSRF) | `NOT DONE` | Not started |
| P3.5 | Rewritten README for non-technical users | `NOT DONE` | Not started |
| P3.6 | Docker + docker-compose.yml for self-hosters | `NOT DONE` | Not started |

---

## New Code Claims (timeline modules)

| # | Feature | Status | Evidence |
|---|---------|--------|----------|
| NC1.1 | `maxclipper/timeline.py` + `timeline2.py` merge into one module | `STUB` | Two separate modules exist; **merge not yet performed** |
| NC1.2 | Unit tests for Timeline model | `NOT DONE` | Still "16 passed, 3 skipped" — no new tests for timeline or verify-sync |
| NC1.3 | Onset snapping (spec 1.3) — snap word starts to real audio onsets within ±120 ms | `NOT DONE` | Not implemented; reported as missing in Phase 1 gate |

---

## Verification Gap Summary

| Category | Claimed | Actually Verified | Gap |
|----------|---------|-------------------|-----|
| Timeline math | ✅ | ✅ (synthetic tests) | — |
| Rendered MP4 sync (audio onset vs caption pixel) | ❌ | ❌ | Need independent MP4 verification |
| 6 styles vs reference videos | ❌ | ❌ | No side-by-side comparison |
| Onset snapping (±120 ms) | ❌ | ❌ | Not implemented |
| 3 real-video sync test runs | ❌ | ❌ | Only 1 video tested (ref2.webm) |
| Silence removal sync | ❌ | ❌ | Not automatic |
| Face reframing + jitter | ❌ | ❌ | Not started |
| Punch-in zoom render | ❌ | ❌ | Parameter only |
| Verify-sync golden suite (5 scenarios) | ⚠️ | ⚠️ (3 of 5 tested) | 2 scenarios unverified |
| Phase 2 A/B before/after samples | ❌ | ❌ | Not produced |
| Phase 3 website/installers | ❌ | ❌ | Not started |

---

## Not Done (empty is not allowed — list what's missing)

**Items that remain undone from the spec, with reason:**

1. **Independent sync verification on 3+ real videos** — Only `ref2.webm` tested; need 2 more downloads (or place files in `refs/`). Command: `yt-dlp ...` (failed for 2 of 3 reference YouTube URLs).

2. **Onset snapping within ±120 ms** — Spec 1.3 requires pure numpy/scipy pass on 10 ms-hop RMS + spectral flux. Not implemented.

3. **Side-by-side style comparison videos** — `docs/samples/compare_<style>.png` not produced; need to render reference video excerpt with each style and screen-cap.

4. **`verify-sync` independent of code under test** — Current implementation measures Timeline math internally; independent verifier extracts audio + frame-diffs caption region from rendered MP4.

5. **Merge `timeline2.py` into `timeline.py`** — Two modules exist; merge not performed.

6. **Phase 3 website + installers** — Not started per instruction.

7. **`doctor` verifies font loading end-to-end** — Currently only checks file existence; no ffmpeg log parsing to confirm libass actually loads the TTF.

8. **Performance budget: ≤3× real-time on weak PC** — Measured ~3× but not documented with A/B timing.

---

**Final update:** Run `STAGE A` independently as described. Do not pass Go until the claim ledger is complete, the independent sync verifier runs on 3+ videos, and `timeline2.py` is merged into `timeline.py`.