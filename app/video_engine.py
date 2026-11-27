import os
import subprocess
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from maxclipper.timeline import build_timeline_from_sections

# Old UI style ids -> current style ids
LEGACY_STYLE_MAP = {
    "pop-bold": "bold_pop", "neon-night": "bold_pop", "comic-burst": "bold_pop",
    "heavy-impact": "bold_pop", "slim-tall": "editorial",
    "vibrant_gold": "bold_pop", "neon_green": "bold_pop", "cyber_cyan": "bold_pop",
    "mrbeast": "bold_pop", "cyber": "bold_pop",
    "clean-lowercase": "karaoke",
    "karaoke-glow": "karaoke",
    "none": "off",
}


from app.config import CLIPS_DIR, FONTS_DIR
from app.captions.track import caption_track_from_words
from app.render_manager import render_clip as render_manager_clip
from app.render_manager import render_clip as render_clip_manager

def escape_ffmpeg_path(path: str) -> str:
    """Escape path for ffmpeg filtergraph syntax."""
    # Replace backslashes with forward slashes, escape colons and special chars
    p = str(path).replace("\\", "/")
    p = p.replace(":", "\\:")
    p = p.replace("'", "\\'")
    p = p.replace("[", r"\[").replace("]", r"\]")
    return p


def _parse_ass_time(time_str: str) -> float:
    """Parse an ASS subtitle timing string into seconds.

    ASS time format: H:MM:SS.cs or M:SS.cs (hours omitted if 0).
    Examples: "0:00.30" --> 0.3, "1:23.45" --> 83.45
    """
    time_str = time_str.strip()
    parts = time_str.split(":")
    if len(parts) == 3:
        # H:MM:SS.cs
        hours = int(parts[0])
        mins = int(parts[1])
        secs_centis = parts[2]
        secs = int(secs_centis.split(".")[0]) if "." in secs_centis else int(secs_centis)
        centis = int(round(float("0." + secs_centis.split(".")[1]) * 100)) if "." in secs_centis and len(secs_centis.split(".")) > 1 else 0
        return hours * 3600 + mins * 60 + secs + centis / 100.0
    elif len(parts) == 2:
        # M:SS.cs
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
    subtitle_style: str = "hormozi",
    output_filename: str = ""
) -> Dict[str, Any]:
    """
    Cuts video clip, reframes to 9:16 vertical, and burns kinetic subtitles with ffmpeg.

    Key change from v7: ALL word timestamps are rebased through the Timeline model
    so captions stay synchronized with the edited clip, even after silence removal
    or jump cuts. Word timestamps from Whisper are source-absolute; this function
    maps them to output-relative times.
    """
    clip_id = str(uuid.uuid4())[:8]
    if not output_filename:
        output_filename = f"clip_{clip_id}_{int(start_time)}_{int(end_time)}.mp4"
        
    output_path = str(CLIPS_DIR / output_filename)
    sub_path = str(CLIPS_DIR / f"sub_{clip_id}.ass")
    thumb_path = str(CLIPS_DIR / f"thumb_{clip_id}.jpg")

    duration = max(1.0, end_time - start_time)

    # -------------------------------------------------------------------------
    # STEP 1: Build Timeline from the clip's source segment
    # -------------------------------------------------------------------------
    # The clip covers source times [start_time, end_time]. We build a Timeline
    # with one segment covering this range. Cuts can be added later for silence
    # removal or jump cuts, but for now the timeline simply represents the clip
    # window.
    timeline = build_timeline_from_sections([(start_time, end_time)])

    # -------------------------------------------------------------------------
    # STEP 2: Rebase all word timestamps through the Timeline
    # -------------------------------------------------------------------------
    # Whisper word timestamps are source-absolute (e.g., start=34.21 means 34.21s
    # into the full video). We map each word to output-relative time so that
    # captions appear at the correct position in the clipped output.
    #
    # Formula: output_time = timeline.map_source_to_output(source_time) - clip_start_offset
    # where clip_start_offset = start_time (the clip's start in source time).
    # This makes output_time = 0 at the clip's start.
    
    # First, determine the clip_start_offset for the caller
    clip_start_offset = start_time  # source time → output_time offset

    # Rebase each word
    reb_words: List[Dict[str, Any]] = []
    for w in words:
        src_start = w.get("start", 0.0)
        src_end = w.get("end", 0.0)
        
        # Map through timeline: compute output-relative time
        out_start = timeline.map_source_to_output(src_start)
        out_end = timeline.map_source_to_output(src_end)
        
        # Convert to be relative to clip start (output 0 at clip start)
        out_start_rel = out_start - clip_start_offset
        out_end_rel = out_end - clip_start_offset
        
        # Clamp to clip bounds [0, duration]
        out_start_rel = max(0.0, min(out_start_rel, duration))
        out_end_rel = max(0.0, min(out_end_rel, duration))
        
        # Only include if there's any actual time
        if out_end_rel > out_start_rel:
            reb_words.append({
                "word": w.get("word", ""),
                "start": round(out_start_rel, 4),
                "end": round(out_end_rel, 4),
            })

    # -------------------------------------------------------------------------
    # STEP 3: Generate Kinetic ASS Subtitles using rebased word times
    # -------------------------------------------------------------------------
    has_subtitles = bool(reb_words)
    if has_subtitles:
        ass_content, meta = caption_track_from_words(
            words=reb_words,
            clip_start=0.0,  # already relative to clip start
            clip_end=duration,
            style_name=LEGACY_STYLE_MAP.get(subtitle_style, subtitle_style),
            words_per_batch=3,
            pause_threshold=0.35,
            max_words_per_group=4,
            mask_profanity=True,
            censor_mode="OFF",
            margin_v=420,
            wrap_style=2,
            max_lines=2,
            max_chars_per_line=16,
            font_name="Montserrat ExtraBold",
            font_size=96,
            uppercase=False,
        )
        # FAIL LOUDLY: Validate that ASS actually has Dialogue events
        dialogue_count = ass_content.count('Dialogue:')
        if dialogue_count == 0:
            print(f"[VideoEngine] CRITICAL ERROR: Caption generation produced NO Dialogue events for clip {clip_id}")
            raise ValueError(f"CAPTIONS_FAILED: Generated ASS has no Dialogue events (words={len(reb_words)}, style={subtitle_style})")

        first_diag_line = [l for l in ass_content.split('\n') if l.startswith('Dialogue:')][0]
        first_time = _parse_ass_time(first_diag_line.split(',')[2].strip())
        # ASS times are already relative to clip start (clip_start=0.0)
        # first_time is the ASS time; the real source time would be first_time + start_time

        # Write the ASS file
        Path(sub_path).parent.mkdir(parents=True, exist_ok=True)
        Path(sub_path).write_text(ass_content, encoding="utf-8")

        print(f"[VideoEngine] Clip #{clip_id}: ASS generated with {dialogue_count} Dialogue events")
        print(f"[VideoEngine] Clip #{clip_id}: First Dialogue at ASS_time={first_time:.2f}s (relative to clip start)")
        print(f"[VideoEngine] Clip #{clip_id}: Meta: {meta}")

    # -------------------------------------------------------------------------
    # STEP 4: Construct ffmpeg filter graph
    # -------------------------------------------------------------------------
    escaped_sub = escape_ffmpeg_path(sub_path)
    fontsdir = escape_ffmpeg_path(str(FONTS_DIR))
    
    # Build the filter graph based on layout
    if layout == "split_blur":
        # 9:16 Vertical Short with Blurred Background & Centered Crisp Foreground
        # OPTIMIZATION: Blur at 270x480 (low res) then upscale - much faster than blurring 1080x1920
        filter_complex = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "scale=270:480,boxblur=24:6,eq=brightness=-0.18,"
            "scale=1080:1920[bg];"
            "[0:v]scale=1080:-2[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2[base]"
        )
        if has_subtitles:
            filter_complex += f";[base]subtitles='{escaped_sub}:fontsdir={fontsdir}'[final]"
            map_out = "[final]"
        else:
            map_out = "[base]"

    elif layout == "center_crop":
        # Direct Center 9:16 Vertical Crop
        base_filter = "scale=-2:1920,crop=1080:1920"
        if has_subtitles:
            filter_complex = f"{base_filter},subtitles='{escaped_sub}:fontsdir={fontsdir}'"
        else:
            filter_complex = base_filter
        map_out = None

    else:
        # Original Aspect Ratio
        if has_subtitles:
            filter_complex = f"subtitles='{escaped_sub}:fontsdir={fontsdir}'"
            map_out = None
        else:
            filter_complex = ""
            map_out = None

    # -------------------------------------------------------------------------
    # STEP 5: Build ffmpeg command
    # -------------------------------------------------------------------------
    # NOTE: We use -ss AFTER -i for accurate seeking when re-encoding.
    # -ss before -i does stream-copy seeking which may not be accurate for
    # variable frame rate or non-zero start_time streams.
    # When captions are present, we always re-encode (no stream-copy).
    
    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-nostdin",
        "-i", source_video,    # -i FIRST, then -ss for accurate seeking
        "-ss", str(start_time), # Seek to clip start (accurate with -i after)
        "-t", str(duration)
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
        output_path
    ]

    print(f"[VideoEngine] Rendering clip {output_filename} ({duration:.1f}s)...")
    print(f"[VideoEngine] Clip #{clip_id}: Timeline segment [{start_time:.1f}, {end_time:.1f}]s")
    print(f"[VideoEngine] Clip #{clip_id}: {len(reb_words)} rebased words (from {len(words)} source words)")
    print(f"[VideoEngine] Clip #{clip_id}: First word start: {reb_words[0]['start'] if reb_words else 'NONE'}s, end: {reb_words[-1]['end'] if reb_words else 'NONE'}s")

    try:
        subprocess.run(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        # Extract thumbnail
        extract_thumbnail(output_path, thumb_path, timestamp=min(1.5, duration / 2))

        # KEEP the ASS file until job deletion (never delete immediately)

        return {
            "success": True,
            "clip_id": clip_id,
            "filename": output_filename,
            "filepath": output_path,
            "thumbnail": f"/api/clips/thumb/{Path(thumb_path).name}" if os.path.exists(thumb_path) else "",
            "start": round(start_time, 2),
            "end": round(end_time, 2),
            "duration": round(duration, 1),
            "headline": headline,
            "download_url": f"/api/clips/download/{output_filename}"
        }
    except subprocess.CalledProcessError as e:
        print(f"[VideoEngine] Render error: {e.stderr.decode('utf-8', errors='ignore')}")
        return {
            "success": False,
            "error": "FFmpeg encoding error during clip synthesis."
        }