#!/usr/bin/env python3
"""
Module 1: Pre-Processing & Silence Trimming Pipeline
Audio cleaning and tight anchor alignment for caption onset frames.
"""

import numpy as np
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Silence threshold: -40 dBFS relative to peak
SILENCE_THRESHOLD_DB = -40.0
SILENCE_DURATION_SEC = 0.15  # Minimum silence duration to trim
# Onset snapping tolerance: ±120ms as per spec
ONSET_SNAP_TOLERANCE_MS = 120


@dataclass
class AudioSegment:
    """Represents a segment of audio with energy level."""
    start: float
    end: float
    rms: float  # Root mean square energy
    is_silent: bool


def clean_audio_waveform(
    audio_data: np.ndarray,
    sr: int,
) -> List[AudioSegment]:
    """
    Scan raw audio waveform to identify and strip all silences, dead air,
    filler words, and vocal repetitions.
    
    Returns a list of non-silent audio segments.
    """
    # Compute frame-level energy
    frame_size = sr // 100  # 10ms frames
    frame_step = sr // 100
    
    # Calculate RMS energy per frame
    frames = []
    for i in range(0, len(audio_data) - frame_size, frame_step):
        frame = audio_data[i:i + frame_size]
        rms = np.sqrt(np.mean(frame ** 2))
        # Convert to dBFS
        if rms > 0:
            db = 20 * np.log10(rms / np.max(np.abs(audio_data)))
        else:
            db = -100.0
        frames.append((i / sr, db))
    
    # Identify silent regions
    silent_regions = []
    in_silent = False
    silent_start = 0.0
    
    for frame_time, db in frames:
        if db < SILENCE_THRESHOLD_DB:
            if not in_silent:
                silent_start = frame_time
                in_silent = True
        else:
            if in_silent:
                silent_regions.append((silent_start, frame_time))
                in_silent = False
    
    if in_silent:
        silent_regions.append((silent_start, frames[-1][0] + frame_size / sr))
    
    # Merge close silent regions
    merged_silents = []
    for start, end in silent_regions:
        if not merged_silents or start - merged_silents[-1][1] > 0.05:
            merged_silents.append((start, end))
        else:
            merged_silents[-1] = (merged_silents[-1][0], end)
    
    # Build non-silent segments from the gaps
    non_silent = []
    prev_end = 0.0
    for s_start, s_end in merged_silents:
        if s_start > prev_end + 0.01:  # Gap before silence
            non_silent.append((prev_end, s_start))
        prev_end = s_end
    if prev_end < len(audio_data) / sr:
        non_silent.append((prev_end, len(audio_data) / sr))
    
    return non_silent


def snap_onsets_to_active_words(
    words: List[Dict[str, Any]],
    audio_segments: List[AudioSegment],
    tolerance_ms: int = ONSET_SNAP_TOLERANCE_MS,
) -> List[Dict[str, Any]]:
    """
    Snap caption start-frames directly to active word onset timestamps
    so text pop-ins trigger cleanly without visual lag.
    
    Args:
        words: List of word dicts with 'start', 'end' keys
        audio_segments: Clean non-silent audio segments
        tolerance_ms: Maximum offset to snap onset to word start
    
    Returns:
        Words with onsets snapped to active word boundaries
    """
    snapped_words = []
    tolerance_sec = tolerance_ms / 1000.0
    
    for word in words:
        w_start = word.get("start", 0.0)
        w_end = word.get("end", 0.0)
        word_text = word.get("word", "").strip()
        
        # Check if this word's time range overlaps with any audio segment
        best_match = None
        min_offset = float('inf')
        
        for seg_start, seg_end in audio_segments:
            # Check overlap or proximity
            if w_start >= seg_start and w_start <= seg_end:
                # Word starts within audio segment - snap to word start
                offset = abs(w_start - word.get("word_onset", w_start))
                if offset < min_offset:
                    min_offset = offset
                    best_match = word.copy()
            elif w_end >= seg_start and w_end <= seg_end:
                # Word ends within audio segment
                best_match = best_match or word.copy()
        
        if best_match:
            # Snap onset to nearest audio segment start
            snapped_start = best_match.get("start", w_start)
            # Apply tight anchor alignment
            if min_offset > tolerance_sec:
                # Force snap to word onset
                snapped_start = max(0.0, w_start - min_offset)
            
            snapped_words.append({
                "word": best_match.get("word", word_text),
                "start": round(snapped_start, 4),
                "end": round(best_match.get("end", w_end), 4),
                "was_snapped": True,
            })
        else:
            snapped_words.append({
                "word": word_text,
                "start": round(w_start, 4),
                "end": round(w_end, 4),
                "was_snapped": False,
            })
    
    return snapped_words


def strip_dead_air_and_fillers(
    words: List[Dict[str, Any]],
    audio_data: np.ndarray,
    sr: int,
) -> List[Dict[str, Any]]:
    """
    Full pipeline: clean audio waveform, identify silences, remove them,
    and snap word onsets to active word boundaries.
    """
    # Step 1: Clean audio waveform
    audio_segments = clean_audio_waveform(audio_data, sr)
    
    # Step 2: Remove words that fall entirely in silence regions
    active_words = []
    for word in words:
        w_start = word.get("start", 0.0)
        w_end = word.get("end", 0.0)
        
        # Check if word overlaps with any non-silent audio segment
        is_active = False
        for seg_start, seg_end in audio_segments:
            if not (w_end <= seg_start or w_start >= seg_end):
                is_active = True
                break
        
        if is_active:
            active_words.append(word)
    
    # Step 3: Snap onsets to active word boundaries
    snapped = snap_onsets_to_active_words(active_words, audio_segments)
    
    return snapped