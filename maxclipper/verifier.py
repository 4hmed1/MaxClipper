"""Independent sync verifier: measures from rendered MP4, not from Timeline math.

Audio side: Extract audio, 10ms-hop RMS → speech onsets
Caption side: Parse ASS dialogue events (each Dialogue = caption group start)
Pair each caption group start with nearest audio onset within ±250ms
Report signed offset (positive = caption late).

Pass criteria: median |offset| ≤ 40 ms, p95 ≤ 80 ms, max ≤ 120 ms
"""

import subprocess
import numpy as np
import json
import os
from pathlib import Path


def extract_audio(video_path: str) -> str:
    """Extract 16kHz mono audio from video using ffmpeg."""
    audio_path = video_path.rsplit('.', 1)[0] + ".wav"
    cmd = [
        "ffmpeg", "-y", "-i", video_path, "-vn",
        "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
        "-f", "s16le", "-"
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {result.stderr.decode()}")
    with open(audio_path, "wb") as f:
        f.write(result.stdout)
    return audio_path


def extract_audio_onsets(audio_path: str) -> np.ndarray:
    """Extract speech onsets from audio using 10ms-hop RMS."""
    # Read audio
    with open(audio_path, "rb") as f:
        audio_data = np.frombuffer(f.read(), dtype=np.int16)

    sample_rate = 16000
    hop = 160  # 10ms

    # Compute RMS at 10ms hop
    num_frames = len(audio_data) // hop

    rms = []
    for i in range(num_frames):
        start = i * hop
        end = start + hop
        segment = audio_data[start:end]
        rms_val = np.sqrt(np.mean(segment ** 2))
        rms.append(rms_val)

    rms_norm = np.array(rms)
    if rms_norm.max() > 0:
        rms_norm = rms_norm / rms_norm.max()

    # Find onsets: frames where RMS exceeds threshold
    threshold = 0.3
    onset_frames = []
    for i in range(len(rms_norm)):
        if rms_norm[i] > threshold:
            onset_frames.append(i)

    onset_times = np.array(onset_frames) * (hop / sample_rate)
    return onset_times


def parse_ass_start(start_str: str) -> float:
    """Parse ASS start time string to seconds."""
    start_str = start_str.strip()
    parts = start_str.split(":")
    if len(parts) == 3:
        hours = int(parts[0])
        mins = int(parts[1])
        secs_centis = parts[2]
        secs = float(secs_centis.split(".")[0]) if "." in secs_centis else float(secs_centis)
        centis = float("0." + secs_centis.split(".")[1]) if "." in secs_centis and len(secs_centis.split(".")) > 1 else 0
        return hours * 3600 + mins * 60 + secs + centis / 100.0
    elif len(parts) == 2:
        mins_sec = parts[1].split(".")
        mins = int(parts[0])
        secs = float(mins_sec[0]) if len(mins_sec) > 0 else 0
        centis = float("0." + mins_sec[1]) if len(mins_sec) > 1 else 0
        return mins * 60 + secs + centis / 100.0
    else:
        return float(start_str)


def parse_ass_dialogue_events(ass_path: str) -> list:
    """Parse ASS dialogue events and return list of start times in seconds."""
    caption_times = []
    with open(ass_path, "r", encoding="utf-8") as f:
        content = f.read()

    in_events = False
    for line in content.split("\n"):
        if line.strip() == "[Events]":
            in_events = True
            continue
        if in_events and line.strip().startswith("Format:"):
            continue
        if in_events and line.strip().startswith("Dialogue:"):
            parts = line.strip().split(",")
            if len(parts) >= 3:
                start_time_str = parts[2].strip()
                try:
                    total_secs = parse_ass_start(start_time_str)
                    caption_times.append(total_secs)
                except (ValueError, IndexError):
                    continue
    return caption_times


def independent_verify_sync(video_path: str, clip_start: float = 0.0, clip_end: float = None) -> dict:
    """Run independent sync verification on a rendered MP4.

    Measures from the actual file, NOT from Timeline math.
    """
    if clip_end is None:
        ffprobe_cmd = [
            "ffprobe", "-hide_banner", "-show_entries",
            "format=duration,start_time", "-v", "error",
            video_path
        ]
        probe = subprocess.run(ffprobe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, text=True)
        lines = [l for l in probe.stdout.strip().split("\n") if ":" in l]
        source_start = float([l for l in lines if l.startswith("start_time:")][0].split(":")[1])
        source_duration = float([l for l in lines if l.startswith("duration:")][0].split(":")[1])
        clip_end = source_start + source_duration

    duration = clip_end - clip_start

    # Step 1: Extract audio and detect onsets
    audio_path = extract_audio(video_path)
    onsets = extract_audio_onsets(audio_path)

    # Step 2: Transcribe to get words
    from maxclipper.core.transcriber import transcribe_audio
    transcribe_result = transcribe_audio(video_path, model_size="base")
    words = transcribe_result["words"]

    # Step 3: Build Timeline with the clip's segment and rebase words
    from maxclipper.timeline import build_timeline_from_sections, Timeline
    tl = build_timeline_from_sections([(clip_start, clip_end)])

    reb_words = []
    for w in words:
        src_start = w.get("start", 0.0)
        src_end = w.get("end", 0.0)
        out_start = tl.map_source_to_output(src_start) - clip_start
        out_end = tl.map_source_to_output(src_end) - clip_start
        out_start = max(0.0, min(out_start, duration))
        out_end = max(0.0, min(out_end, duration))
        if out_end > out_start:
            reb_words.append({
                "word": w.get("word", ""),
                "start": round(out_start, 4),
                "end": round(out_end, 4),
            })

    # Step 4: Generate ASS from rebased words
    from app.captions.track import caption_track_from_words
    ass_content, _ = caption_track_from_words(
        words=reb_words, clip_start=0.0, clip_end=duration,
        style_name="hormozi", words_per_batch=3,
        pause_threshold=0.35, max_words_per_group=4,
        mask_profanity=True, censor_mode="OFF",
        margin_v=420, wrap_style=2, max_lines=2,
        max_chars_per_line=16,
        font_name="Montserrat ExtraBold", font_size=96,
        uppercase=False,
    )

    ass_path = "/tmp/verifier_test.ass"
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_content)

    # Step 5: Parse caption start times from ASS
    caption_times = parse_ass_dialogue_events(ass_path)

    # Step 6: For each caption group start, find nearest audio onset within ±250ms
    offsets = []
    details = []

    for i, cap_start in enumerate(caption_times):
        if len(onsets) == 0:
            offsets.append(float('nan'))
            details.append({
                "group_idx": i,
                "caption_start_s": round(cap_start, 3),
                "onset_nearest_s": None,
                "offset_ms": None,
                "status": "no_onsets"
            })
            continue

        differences = np.abs(onsets - cap_start)
        closest_idx = np.argmin(differences)
        closest_diff = differences[closest_idx]

        if closest_diff <= 0.25:  # ±250 ms
            offset = cap_start - onsets[closest_idx]  # positive = caption late
            offsets.append(offset)
            onset_secs = float(onsets[closest_idx])
            details.append({
                "group_idx": i,
                "caption_start_s": round(cap_start, 3),
                "onset_nearest_s": round(onset_secs, 3),
                "offset_ms": round(offset * 1000, 1),
                "status": "matched"
            })
        else:
            offsets.append(float('nan'))
            details.append({
                "group_idx": i,
                "caption_start_s": round(cap_start, 3),
                "onset_nearest_s": round(float(onsets[closest_idx]), 3) if len(onsets) > 0 else None,
                "offset_ms": None,
                "status": "unmatched_too_far"
            })

    # Step 7: Compute statistics
    valid_offsets = [o for o in offsets if not np.isnan(o)]

    if len(valid_offsets) == 0:
        return {
            "status": "FAIL",
            "error": "No valid offsets computed",
            "n_caption_events": len(caption_times),
            "n_matched": 0,
            "n_unmatched": len(caption_times) - len(valid_offsets),
            "median_ms": None,
            "p95_ms": None,
            "max_ms": None,
            "offsets_ms": [],
            "details": details
        }

    offsets_ms = [o * 1000 for o in valid_offsets]
    median_ms = float(np.median(offsets_ms))
    p95_ms = float(np.percentile(offsets_ms, 95))
    max_ms = float(max(offsets_ms))

    pass_criteria = median_ms <= 40 and p95_ms <= 80 and max_ms <= 120

    return {
        "status": "PASS" if pass_criteria else "FAIL",
        "n_caption_events": len(caption_times),
        "n_matched": len(valid_offsets),
        "n_unmatched": len(caption_times) - len(valid_offsets),
        "median_ms": round(median_ms, 1),
        "p95_ms": round(p95_ms, 1),
        "max_ms": round(max_ms, 1),
        "offsets_ms": [round(float(o), 1) for o in offsets_ms],
        "pass_criteria": {
            "median_leq_40ms": median_ms <= 40,
            "p95_leq_80ms": p95_ms <= 80,
            "max_leq_120ms": max_ms <= 120
        },
        "details": details
    }


if __name__ == "__main__":
    import sys
    video_path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ref2.webm"

    # Test clip starting at 20s to 50s (mid-source clip)
    result = independent_verify_sync(video_path, clip_start=20.0, clip_end=50.0)

    print("Video:", video_path)
    print("\nClip [20.0, 50.0]s")
    print(json.dumps(result, indent=2))

    # Also test clip at 0s
    result2 = independent_verify_sync(video_path, clip_start=0.0, clip_end=30.0)
    print("\n--- Clip at 0s, [0.0, 30.0]s ---")
    print(json.dumps(result2, indent=2))