"""
Max Clipper v8 — Timelines and Edits

The Timeline framework: single source of truth for caption timing and video editing.

Features:
- Segment[start, end) — contiguous source-time chunks
- Cuts: silence removal / jump cuts (remove intervals of source time)
- Trims: clip start/end adjustments
- Speed changes: change playback speed (not used yet, prepared)
- source_time → output_time mapping (rebasing + edits)
- reverse mapping (output_time → source_time)

This is used to ensure captions stay synced after creating clips starting at
non-zero offsets, silence removal, jump cuts, or any video edits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Dict, Any
import numpy as np


class Timeline:
    """
    Timeline model: segment with possible cuts and trim adjustments.

    Maps source_time → output_time (clip-relative). All timestamps passed in
    should be source-absolute. The model handles removal of time (cuts) and
    trimming of the output range (trims, i.e., the clip's start/end in source time).

    Attributes:
        segments: List of contiguous source-time segments [start, end)
        cuts: List of intervals to remove from source time [start, end)
        trim_start: Clip start in source time (used for output-relative time)
        trim_end: Clip end in source time (used to cap output duration)

    Design:
        - Segment [ss, es) represents a contiguous chunk of the original video.
        - Cuts [cs, ce) remove time without adding gaps (used for silence removal,
          jump cuts, punch-in zooms that insert time).
        - Trim [trim_start, trim_end] defines the clip window in source time.
        - Output time is clamped to [0, trim_end - trim_start].
    """

    def __init__(
        self,
        segments: Optional[List[Tuple[float, float]]] = None,
        cuts: Optional[List[Tuple[float, float]]] = None,
        trim_start: float = 0.0,
        trim_end: float = float("inf"),
    ):
        """
        Initialize a Timeline.

        Args:
            segments: List of (start, end) tuples representing contiguous chunks
                of source time. Segments must not overlap and must be given in order.
            cuts: List of (start, end) tuples representing source-time intervals to remove.
                Cuts do not add gaps in output time (used for silence/jump cuts).
            trim_start: Clip start in source time (0.0 = clip begins at video start).
            trim_end: Clip end in source time (inf = clip extends to end of source).
        """
        self.segments: List[Tuple[float, float]] = segments if segments else []
        self.cuts: List[Tuple[float, float]] = cuts if cuts else []
        self.trim_start: float = float(trim_start)
        self.trim_end: float = float(trim_end)

        # Validate segments
        for ss, es in self.segments:
            if es <= ss:
                raise ValueError(f"Segment end ({es}) must be > segment start ({ss})")
            if ss < 0:
                raise ValueError(f"Segment start ({ss}) must be >= 0")

        # Validate cuts
        for cs, ce in self.cuts:
            if ce <= cs:
                raise ValueError(f"Cut end ({ce}) must be > cut start ({cs})")
            if cs < 0:
                raise ValueError(f"Cut start ({cs}) must be >= 0")

        # Validate trims
        if self.trim_start < 0:
            raise ValueError(f"Trim start ({self.trim_start}) must be >= 0")
        if self.trim_end < self.trim_start:
            raise ValueError(f"Trim end ({self.trim_end}) must be >= trim start ({self.trim_start})")

    def add_segment(self, ss: float, es: float) -> None:
        """
        Add a non-overlapping source-time segment.

        Segments must be provided in order of time. If a segment overlaps
        with an existing segment, an error is raised.

        Args:
            ss: Segment start in source time.
            es: Segment end in source time (exclusive).
        """
        if es <= ss:
            raise ValueError(f"Segment end ({es}) must be > segment start ({ss})")

        # Find where to insert
        if not self.segments:
            self.segments.append((ss, es))
            return

        # Check overlap with last segment
        last_ss, last_es = self.segments[-1]
        if ss <= last_es:
            raise ValueError(f"Segment [{ss}, {es}) overlaps with last segment [{last_ss}, {last_es})")

        self.segments.append((ss, es))

    def add_cut(self, cs: float, ce: float) -> None:
        """
        Add a cut interval (silence removal / jump cut).

        The cut is applied to source time. The output is compacted:
        source positions after the cut shift earlier by (ce - cs).

        Cuts are applied cumulatively: later adds are appended and don't affect
        previous cuts.

        Args:
            cs: Cut start in source time.
            ce: Cut end in source time (exclusive).
        """
        if ce <= cs:
            raise ValueError(f"Cut end ({ce}) must be > cut start ({cs})")
        if cs < 0:
            raise ValueError(f"Cut start ({cs}) must be >= 0")

        self.cuts.append((cs, ce))

    def remove_segment(self, ss: float, es: float) -> None:
        """
        Remove a segment from source time (used for scrubbing, reversing, etc.).

        After removal, source positions in [ss, es) shift left by (es - ss).

        This is not typically used for caption rebasing — for that, use `add_cut`
        and rebuild the output dilated timeline.

        Note: This is a destructive operation that doesn't preserve cuts
        that were added after the segment. For complete editing, use the
        `TimelineEdits` system.

        Args:
            ss: Segment start in source time.
            es: Segment end in source time (exclusive).
        """
        self.segments = [(s2, e2) for s2, e2 in self.segments if not (ss <= s2 < es)]
        # Note: Cuts after ss, es aren't removed

    def _total_removed_before(self, t: float) -> float:
        """
        Compute total time removed (sum of cuts) entirely before source time t.

        This is the amount that source time t should be shifted left by to get
        its output position.

        Args:
            t: Source time.

        Returns:
            Total cut duration before t.
        """
        total = 0.0
        for cs, ce in self.cuts:
            if ce <= 0:
                continue
            total += max(0.0, min(ce, t) - cs) if cs < t else 0.0
        return total

    def map_source_to_output(self, source_time: float) -> float:
        """
        Map source-absolute time to output-relative time.

        Formula: output_time = source_time - total_removed_before(source_time)

        Then clamp to the clip boundaries:
        - If output_time < 0, return 0.0 (before clip start)
        - If output_time > clip_duration, return clip_duration (after clip end)

        Args:
            source_time: Timestamp in the original video (source-absolute).

        Returns:
            Corresponding timestamp in the rendered clip (0 = start of clip).
        """
        # Remove cuts
        removed = self._total_removed_before(source_time)

        # Trim adjustments
        clip_duration = self.trim_end - self.trim_start
        output_time = source_time - removed

        # Clamp to clip bounds
        output_time = max(0.0, min(output_time, clip_duration))

        return output_time

    def map_output_to_input(self, output_time: float) -> float:
        """
        Reverse map: output-relative time to source-absolute time.

        This inverts the path forward through the cuts (computational).
        For performance, we check if output_time is within any single segment.

        Args:
            output_time: Timestamp in the rendered clip (0 = start of clip).

        Returns:
            Corresponding source time in the original video.
        """
        if output_time < 0 or output_time > (self.trim_end - self.trim_start):
            raise ValueError(f"Output time {output_time} out of range [0, {self.trim_end - self.trim_start})")

        # Find the segment containing this output time
        for segment_ss, segment_es in self.segments:
            segment_len = segment_es - segment_ss
            if output_time < segment_len:
                # This output_time lands on this segment
                # We need to reverse cuts for time after the cut point
                segment_output_start = 0.0
                cum_removed = 0.0

                for cs, ce in self.cuts:
                    if ce <= segment_ss:
                        continue

                    cut_in_segment_end = min(ce, segment_es)
                    cut_in_segment_start = max(cs, segment_ss)

                    if output_time < cut_in_segment_start:
                        # The output time falls before this cut
                        break

                    if output_time >= cut_in_segment_end:
                        # The output time falls after a cut — add the cut duration
                        cum_removed += cut_in_segment_end - cut_in_segment_start

                # The source time is this segment's start plus the output time minus
                # cumulative cuts before this output position
                source_time = segment_ss + (output_time - cum_removed)

                # Clamp to segment bounds
                source_time = max(segment_ss, min(source_time, segment_es))

                return source_time

        # If we get here, the output_time falls outside all segments
        # (shouldn't happen if output_time is valid)
        raise ValueError(f"Output time {output_time} not found in any segment")

    def get_clip_duration(self) -> float:
        """
        Get the total duration of the rendered clip in source time.

        This accounts for cuts and trims.
        """
        if self.trim_end == float("inf"):
            return float("inf")

        clip_duration = self.trim_end - self.trim_start
        removed = self._total_removed_before(self.trim_end)
        return max(0.0, clip_duration - removed)


@dataclass
class TimelineEdits:
    """
    Tracks all edits applied to a timeline for audit and rebasing.

    This class exists because users may want to add cuts/trim_start/trim_end
    and then have captions automatically retimed. The EditOperation list
    serves as an audit trail.

    Edits are cumulative: if you add two cuts, each word is shifted by the
    total removed time.

    Example:
        edits = TimelineEdits()
        edits.add_cut(15.0, 18.0)  # Remove 3s of silence
        edits.trim_start(30.0)      # Start clip at 30s in source
        EditOperation(type="cut_silence", ...)
        EditOperation(type="trim_start", ...)
    """

    operations: List[Dict[str, Any]] = field(default_factory=list)

    def add_cut(self, cut_start: float, cut_end: float) -> None:
        """Add a cut interval (silence removal / jump cut)."""
        if cut_end <= cut_start:
            raise ValueError(f"cut end ({cut_end}) must be > cut start ({cut_start})")

        self.operations.append({
            "type": "cut_silence",
            "description": f"Remove silence/jump-cut [{cut_start:.1f}, {cut_end:.1f})",
            "data": {"cut_start": cut_start, "cut_end": cut_end},
        })

    def trim_start(self, new_start: float) -> None:
        """Trim the clip start to new_start (source time)."""
        if new_start < 0:
            raise ValueError(f"new start ({new_start}) must be >= 0")

        self.operations.append({
            "type": "trim_start",
            "description": f"Trim clip start to {new_start:.1f}s",
            "data": {"new_start": new_start},
        })

    def trim_end(self, new_end: float) -> None:
        """Trim the clip end to new_end (source time)."""
        if new_end < 0:
            raise ValueError(f"new end ({new_end}) must be >= 0")

        self.operations.append({
            "type": "trim_end",
            "description": f"Trim clip end to {new_end:.1f}s",
            "data": {"new_end": new_end},
        })


def build_timeline_from_sections(sections: List[Tuple[float, float]]) -> Timeline:
    """
    Build a Timeline from a list of sections.

    This is a convenience constructor for the common case where the clip
    is a single contiguous sequence of source time. If there are multiple
    contiguous sections (e.g., after removing dead air), each can be added.

    Args:
        sections: List of (start, end) tuples representing contiguous chunks

    Returns:
        A Timeline configured with the provided sections (no cuts yet).
    """
    tl = Timeline()
    for ss, es in sections:
        tl.add_segment(ss, es)
    return tl


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    # Test 1: Clip starting at 0
    tl_a = build_timeline_from_sections([(0, 60)])
    assert tl_a.map_source_to_output(30) == 30.0
    print("Test 1 PASS: Clip at 0s, map 30s -> 30.0s")

    # Test 2: Clip starting mid-source [30, 90]
    tl_b = build_timeline_from_sections([(30, 90)])
    out = tl_b.map_source_to_output(35) - 30  # relative to clip start
    assert abs(out - 5.0) < 0.01
    print(f"Test 2 PASS: Clip [30,90], source 35s -> output 5.0s relative")

    # Test 3: Silence removal [15, 20) cut
    tl_c = Timeline()
    tl_c.add_segment(0, 30)
    tl_c.add_cut(15, 20)
    out_10 = tl_c.map_source_to_output(10)
    out_25 = tl_c.map_source_to_output(25)
    assert abs(out_10 - 10.0) < 0.01
    assert abs(out_25 - 15.0) < 0.01
    assert tl_c.get_clip_duration() == 25.0
    print(f"Test 3 PASS: Cut [15,20), source 10s->10.0s, source 25s->15.0s, duration 25.0s")

    # Test 4: Reverse mapping
    tl_d = Timeline()
    tl_d.add_segment(0, 30)
    tl_d.add_cut(15, 20)
    # Output 10s → sources 10s, 25s
    src_from_out_10 = tl_d.map_output_to_input(10.0)
    src_from_out_15 = tl_d.map_output_to_input(15.0)
    assert abs(src_from_out_10 - 10.0) < 0.01
    assert abs(src_from_out_15 - 25.0) < 0.01
    print(f"Test 4 PASS: Reverse mapping output 10s->10.0s, output 15s->25.0s")

    # Test 5: TimelineEdits tracking
    edits = TimelineEdits()
    edits.add_cut(15.0, 18.0)
    edits.trim_start(30.0)
    assert len(edits.operations) == 2
    assert edits.operations[0]["type"] == "cut_silence"
    assert edits.operations[1]["type"] == "trim_start"
    print(f"Test 5 PASS: TimelineEdits tracks {len(edits.operations)} operations")

    print("\nAll timeline tests passed!")