import os
import sys
import subprocess
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from maxclipper.timeline import build_timeline_from_sections

# ---------------------------------------------------------------------------
# app/captionkit/ holds the tested caption engine.
# ---------------------------------------------------------------------------

# UI / API caption style ids -> the two styles the tested engine implements.
CAPTION_STYLE_MAP = {
    # editorial family
    "editorial": "editorial",
    "slim-tall": "editorial",
    "minimalist": "editorial",
    "clean": "editorial",
    "clean-lowercase": "editorial",
    "karaoke": "editorial",
    "karaoke-glow": "editorial",
    # bold family
    "bold": "bold",
    "bold_pop": "bold",
    "pop-bold": "bold",
    "hormozi": "bold",
    "neon-night": "bold",
    "comic-burst": "bold",
    "heavy-impact": "bold",
    "beast": "bold",
    "highlighter": "bold",
    "maxclipper": "bold",
    "vibrant_gold": "bold",
    "neon_green": "bold",
    "cyber_cyan": "bold",
    "cyber": "bold",
    "mrbeast": "bold",
}

# Style ids that mean "do not caption this clip".
CAPTIONS_OFF = {"none", "off", "no_captions", ""}


from app.config import CLIPS_DIR, FONTS_DIR


def resolve_caption_style(style_id: str) -> Optional[str]:
    """Map a UI/API style id to 'editorial', 'bold', or None (captions off).

    Raises ValueError for unknown ids so the caller can surface a visible error.
    """
    key = (style_id or "").strip().lower()
    if key in CAPTIONS_OFF:
        return None
    if key in CAPTION_STYLE_MAP:
        return CAPTION_STYLE_MAP[key]
    raise ValueError(
        "Unknown caption style %r. Valid styles: %s, or 'none'."
        % (style_id, ", ".join(sorted(CAPTION_STYLE_MAP)))
    )


def escape_ffmpeg_path(path: str) -> str:
    """Escape path for ffmpeg filtergraph syntax."""
    p = str(path).replace("\\", "/")
    p = p.replace(":", "\\:")
    p = p.replace("'", "\\'")
    p = p.replace("[", r"\[").replace("]", r"\]")
    return p


def _parse_ass_time(time_str: str) -> float:
    """Parse an ASS subtitle timing string into seconds."""
    time_str = time_str.strip()
    parts = time_str.split(":")
    if len(parts) == 3:
        hours = int(parts[0])
        mins = int(parts[1])
        secs_centis = parts[2]
        secs = int(secs_centis.split(".")[0]) if "." in secs_centis else int(secs_centis)
        centis = int(round(float("0." + secs_centis.split(".")[1]) * 100)) if "." in secs_centis and len(secs_centis.split(".")) > 1 else 0
        return hours * 3600 + mins * 60 + secs + centis / 100.0
    elif len(parts) == 2:
        mins_sec = parts[1].split(".")
        mins = int(parts[0])
        secs = int(mins_sec[0]) if len(mins_sec) > 0 else 0
        centis = int(round(float("0." + mins_sec[1]) * 100)) if len(mins_sec) > 1 else 0
        return mins * 60 + secs + centis / 100.0
    else:
        raise ValueError(f"Cannot parse ASS time format: {time_str}")


def extract_thumbnail(video_path: str, output_thumb: str, timestamp: float = 1.0) -> str:
    """Generate high-quality JPEG thumbnail."""
    try:
        cmd = [
            "ffmpeg",
            "-y",
            "-ss", str(timestamp),
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",
            output_thumb
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return output_thumb
    except Exception as e:
        print(f"[VideoEngine] Thumbnail error: {e}")
        return ""


def render_clip(
    source_video: str,
    start_time: float,
    end_time: float,
    words: List[Dict[str, Any]],
    headline: str = "",
    layout: str = "split_blur",
    subtitle_style: str = "bold_pop",
    output_filename: str = ""
) -> Dict[str, Any]:
    """Cut, reframe, and caption a clip.

    Pipeline:
      1. Render a caption-free clip to outputs/nocap/<name> (kept for proofing).
      2. Call the tested engine tools/caption_clip.py caption_video() to burn
         captions onto a temp file.
      3. Atomically replace outputs/clips/<name> with the captioned file.

    If captions are enabled and the engine fails, the job FAILS. A clip is
    never written without captions silently.
    """
    clip_id = str(uuid.uuid4())[:8]
    if not output_filename:
        output_filename = f"clip_{clip_id}_{int(start_time)}_{int(end_time)}.mp4"

    output_path = str(CLIPS_DIR / output_filename)
    nocap_dir = Path(CLIPS_DIR).parent / "nocap"
    nocap_dir.mkdir(parents=True, exist_ok=True)
    nocap_path = str(nocap_dir / output_filename)
    thumb_path = str(CLIPS_DIR / f"thumb_{clip_id}.jpg")

    duration = max(1.0, end_time - start_time)

    # Resolve the caption style up front: unknown id must fail loudly.
    try:
        engine_style = resolve_caption_style(subtitle_style)
    except ValueError as e:
        print(f"[VideoEngine] {e}")
        return {"success": False, "error": str(e)}

    # -------------------------------------------------------------------------
    # STEP 1: Rebase word timestamps to clip-relative time
    # -------------------------------------------------------------------------
    timeline = build_timeline_from_sections([(start_time, end_time)])
    clip_start_offset = start_time

    reb_words: List[Dict[str, Any]] = []
    for w in words:
        src_start = w.get("start", 0.0)
        src_end = w.get("end", 0.0)
        out_start = timeline.map_source_to_output(src_start) - clip_start_offset
        out_end = timeline.map_source_to_output(src_end) - clip_start_offset
        out_start = max(0.0, min(out_start, duration))
        out_end = max(0.0, min(out_end, duration))
        if out_end > out_start:
            reb_words.append({
                "word": w.get("word", ""),
                "start": round(out_start, 4),
                "end": round(out_end, 4),
            })

    # -------------------------------------------------------------------------
    # STEP 2: Build ffmpeg command for the CAPTION-FREE clip
    # -------------------------------------------------------------------------
    if layout == "split_blur":
        filter_complex = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "scale=270:480,boxblur=24:6,eq=brightness=-0.18,"
            "scale=1080:1920[bg];"
            "[0:v]scale=1080:-2[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2[base]"
        )
        map_out = "[base]"
    elif layout == "center_crop":
        filter_complex = "scale=-2:1920,crop=1080:1920"
        map_out = None
    else:
        filter_complex = ""
        map_out = None

    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-nostdin",
        "-i", source_video,
        "-ss", str(start_time),
        "-t", str(duration),
    ]

    if filter_complex:
        if layout == "split_blur":
            ffmpeg_cmd += ["-filter_complex", filter_complex, "-map", map_out, "-map", "0:a?"]
        else:
            ffmpeg_cmd += ["-vf", filter_complex]

    ffmpeg_cmd += [
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "160k",
        "-movflags", "+faststart",
        nocap_path,
    ]

    print(f"[VideoEngine] Rendering caption-free clip {output_filename} ({duration:.1f}s)...")
    print(f"[VideoEngine] Clip #{clip_id}: Timeline segment [{start_time:.1f}, {end_time:.1f}]s")
    print(f"[VideoEngine] Clip #{clip_id}: {len(reb_words)} rebased words (from {len(words)} source words)")

    try:
        subprocess.run(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    except subprocess.CalledProcessError as e:
        print(f"[VideoEngine] Render error: {e.stderr.decode('utf-8', errors='ignore')[-2000:]}")
        return {"success": False, "error": "FFmpeg encoding error during clip synthesis."}

    # -------------------------------------------------------------------------
    # STEP 3: Captions (transcribe the finished clip; fall back to rebased words)
    # -------------------------------------------------------------------------
    if engine_style is None:
        # Captions explicitly off: the caption-free clip IS the final clip.
        os.replace(nocap_path, output_path)
        caption_info = {"source": "off", "style": "none", "events": 0}
    else:
        try:
            from app.captionkit import engine as cc
        except ImportError:
            try:
                from app.captionkit import engine as cc
            except Exception as e:
                return {"success": False, "error": f"Caption engine unavailable: {e}"}
        except Exception as e:
            return {"success": False, "error": f"Caption engine unavailable: {e}"}

        tmp_final = str(CLIPS_DIR / f".tmp_{output_filename}")
        fontsdir = str(FONTS_DIR) if Path(FONTS_DIR).exists() else None

        # Try transcribing the finished captioned clip first (clip-relative onset snapping).
        ok, msg = cc.caption_video(
            nocap_path,
            tmp_final,
            style=engine_style,
            niche="creative",
            words=None,
            fontsdir=fontsdir,
            y=0.74,
        )
        print(f"[VideoEngine] Clip #{clip_id}: caption engine ({engine_style}) -> {msg}")

        if not ok:
            # Fall back to the rebased transcript words with low-precision labeling.
            if not reb_words:
                return {
                    "success": False,
                    "error": "Captions are enabled but this clip has no words to caption.",
                }
            # Rebuild the temp file with rebased words.
            cap_words = [{"w": w["word"], "s": w["start"], "e": w["end"]} for w in reb_words]
            # Re-run caption_video with the rebased words so it doesn't re-transcribe.
            ok2, msg2 = cc.caption_video(
                nocap_path,
                tmp_final,
                style=engine_style,
                niche="creative",
                words=cap_words,
                fontsdir=fontsdir,
                y=0.74,
            )
            print(f"[VideoEngine] Clip #{clip_id}: fallback caption engine ({engine_style}) -> {msg2}")
            if not ok2:
                try:
                    os.remove(tmp_final)
                except OSError:
                    pass
                return {
                    "success": False,
                    "error": f"Captions failed for this clip: {msg2}",
                }
            os.replace(tmp_final, output_path)  # atomic swap
            caption_info = {"source": "low_precision", "style": engine_style,
                            "events": len(cap_words)}
        else:
            os.replace(tmp_final, output_path)  # atomic swap
            caption_info = {"source": "whisper", "style": engine_style, "events": None}

    extract_thumbnail(output_path, thumb_path, timestamp=min(1.5, duration / 2))

    return {
        "success": True,
        "clip_id": clip_id,
        "filename": output_filename,
        "filepath": output_path,
        "nocap_path": nocap_path,
        "thumbnail": f"/api/clips/thumb/{Path(thumb_path).name}" if os.path.exists(thumb_path) else "",
        "start": round(start_time, 2),
        "end": round(end_time, 2),
        "duration": round(duration, 1),
        "headline": headline,
        "caption_meta": caption_info,
        "download_url": f"/api/clips/download/{output_filename}",
    }
