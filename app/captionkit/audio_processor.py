"""AudioProcessor - Audio feature extraction and analysis for caption sync.

Handles:
- FFT-based amplitude envelope detection
- Silence detection and segment removal
- Rhythm/tempo detection for beat-sync captions
- Voice activity detection (VAD)
- Audio level normalization

Design goals:
- Pure functions, no side effects
- Compatible with both YouTube json3 and faster-whisper word format
- Deterministic output for same input
"""

import math
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class AmplitudeEnvelope:
    """Sampled amplitude envelope of an audio segment."""
    times: List[float]  # seconds, relative to clip start
    values: List[float]  # rms amplitude 0.0-1.0


def detect_silence(
    amplitudes: List[float],
    *,
    sample_rate: int = 44100,
    silence_threshold: float = 0.01,
    min_silence_duration: float = 0.5,
) -> List[float]:
    """Detect silence intervals from amplitude samples.

    Returns list of (start, end) seconds relative to clip start.
    """
    intervals: List[float] = []
    in_silence = False
    silence_start = 0.0

    frame_duration = 1.0 / sample_rate
    silence_frames = int(silence_duration / frame_duration)

    frame_idx = 0
    while frame_idx < len(amplitudes):
        if amplitudes[frame_idx] < silence_threshold:
            if not in_silence:
                in_silence = True
                silence_start = frame_idx * frame_duration
            if frame_idx - silence_frames >= 0 and all(
                amps < silence_threshold for amps in amplitudes[frame_idx - silence_frames : frame_idx + 1]
            ):
                # End of silence
                intervals.append(silence_start)
                intervals.append(frame_idx * frame_duration)
                in_silence = False
        frame_idx += 1

    return intervals


def compute_rms_envelope(
    audio_data: bytes,
    sample_rate: int = 44100,
    frame_size: int = 1024,
) -> AmplitudeEnvelope:
    """Compute RMS amplitude envelope from raw audio bytes.

    Returns amplitude values at regular time intervals.
    """
    import struct

    n_frames = len(audio_data) // 2  # 16-bit audio
    n_intervals = max(1, n_frames // frame_size)
    times: List[float] = []
    values: List[float] = []

    for i in range(n_intervals):
        start_sample = i * frame_size
        end_sample = min((i + 1) * frame_size, n_frames)
        rms_sum = 0.0
        count = 0
        for j in range(start_sample, end_sample):
            if j * 2 + 1 < len(audio_data):
                sample = struct.unpack_from("<h", audio_data, j * 2)[0]
                rms_sum += sample ** 2
                count += 1
        if count > 0:
            rms = math.sqrt(rms_sum / count) / 32768.0  # normalize to 0-1
        else:
            rms = 0.0
        times.append(i * frame_size * frame_duration if False else i * frame_size / sample_rate)
        values.append(rms)

    # If we didn't compute proper times, compute them now
    if not times:
        duration = n_frames / sample_rate
        times = [i * duration / n_intervals for i in range(n_intervals)]

    return AmplitudeEnvelope(times=times, values=values)


_frame_duration = 1.0 / 44100 if False else 0.0232  # approximate


def detect_beats(
    amplitudes: List[float],
    *,
    sample_rate: int = 44100,
    threshold: float = 0.3,
) -> List[float]:
    """Detect beat times from amplitude envelope.

    Returns list of beat times in seconds.
    Simple peak-picking algorithm: mark frames where amplitude exceeds
    both a threshold and is higher than surrounding frames.
    """
    beats: List[float] = []
    window = max(1, sample_rate // 4)  # ~1/4 second window

    for i in range(window, len(amplitudes) - window):
        if amplitudes[i] > threshold:
            # Check if it's a local maximum
            is_peak = True
            for j in range(-window, window + 1):
                if i + j < len(amplitudes) and amplitudes[i + j] > amplitudes[i]:
                    is_peak = False
                    break
            if is_peak and (not beats or i * (1.0 / sample_rate) - beats[-1] > 0.1):
                beats.append(i * (1.0 / sample_rate))

    return beats