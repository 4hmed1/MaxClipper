#!/usr/bin/env python3
"""
Module 6: Audio-Visual Sound FX Matrix

4-tier sound effect trigger system synced to subtitle animation markers:
- Whoosh: Phrase transitions, slide cuts, scene entrances
- UI Click/Swipe: Rapid word-by-word text pop-ins & graphic UI triggers
- Typewriter Tap: Incremental typewriter text reveals
- Riser: Tension-building frames preceding major focus reveals
"""

from typing import List, Dict, Any, Optional
import enum
from dataclasses import dataclass


class SFXCategory(enum.Enum):
    """Sound effect categories."""
    WHOOSH = "whoosh"
    UI_CLICK = "ui_click"
    TYPEWRITER_TAP = "typewriter_tap"
    RISER = "riser"


@dataclass
class SFXTrigger:
    """Represents a single sound effect trigger."""
    category: SFXCategory
    trigger_ms: float  # Trigger time in milliseconds from clip start
    target_text: Optional[str] = None  # Optional text pattern to match
    layer: int = 0  # ASS layer number
    volume: float = 1.0  # Volume multiplier (0.0 to 1.0)
    description: str = ""


def compute_sfx_triggers_from_phrases(
    word_groups: List[List[Dict[str, Any]]],
    clip_duration_ms: int,
) -> List[SFXTrigger]:
    """
    Compute Whoosh SFX triggers for phrase transitions and slide cuts.

    Whoosh is triggered at:
    - Phrase boundaries (end of one group/start of next)
    - Slide cuts and scene entrances
    - Every N words or at group transitions
    """
    triggers: List[SFXTrigger] = []

    for group_idx, group in enumerate(word_groups):
        if not group:
            continue

        # Get the end time of this group
        group_end = max(w.get("end", 0) for w in group)
        group_end_ms = group_end * 1000

        # Add whoosh at group transition (except last group)
        if group_idx < len(word_groups) - 1:
            # Trigger at group end / next group start boundary
            next_group_start = min(w.get("start", 0) for w in word_groups[group_idx + 1])
            next_group_start_ms = next_group_start * 1000

            # Midpoint between groups as trigger point
            trigger_ms = (group_end_ms + next_group_start_ms) / 2
            trigger_ms = min(trigger_ms, clip_duration_ms - 10)

            triggers.append(SFXTrigger(
                category=SFXCategory.WHOOSH,
                trigger_ms=trigger_ms,
                description=f"Phrase transition: group {group_idx} → {group_idx + 1}"
            ))

        # Also add whoosh at start of first group (scene entrance)
        if group_idx == 0:
            triggers.append(SFXTrigger(
                category=SFXCategory.WHOOSH,
                trigger_ms=20,  # 20ms after clip start
                description="Scene entrance whoosh"
            ))

    return triggers


def compute_sfx_triggers_from_word_pop_ins(
    words: List[Dict[str, Any]],
    clip_start_ms: int = 0,
) -> List[SFXTrigger]:
    """
    Compute UI Click/Swipe SFX triggers for rapid word-by-word text pop-ins.

    Triggered at exact onset frame of individual word reveals.
    """
    triggers: List[SFXTrigger] = []

    for i, word in enumerate(words):
        word_start = word.get("start", 0.0)
        word_start_ms = word_start * 1000 + clip_start_ms

        # Add UI click at each word onset (with some deduplication)
        # Don't trigger more than once every 50ms
        if i == 0 or (triggers and word_start_ms - triggers[-1].trigger_ms > 50):
            triggers.append(SFXTrigger(
                category=SFXCategory.UI_CLICK,
                trigger_ms=word_start_ms,
                target_text=word.get("word", ""),
                description=f"Word pop-in: '{word.get('word', '')}' at {word_start:.2f}s"
            ))

    return triggers


def compute_sfx_triggers_typewriter(
    words: List[Dict[str, Any]],
    clip_start_ms: int = 0,
) -> List[SFXTrigger]:
    """
    Compute Typewriter Tap SFX triggers for incremental typewriter text reveals.

    Single isolated tap sound synced per letter/word.
    """
    triggers: List[SFXTrigger] = []

    for i, word in enumerate(words):
        word_start = word.get("start", 0.0)
        word_start_ms = word_start * 1000 + clip_start_ms

        # Typewriter tap at each word start, but spaced out
        # One tap per word, not per letter (simpler)
        triggers.append(SFXTrigger(
            category=SFXCategory.TYPEWRITER_TAP,
            trigger_ms=word_start_ms,
            target_text=word.get("word", ""),
            description=f"Typewriter tap: '{word.get('word', '')}'"
        ))

    return triggers


def compute_sfx_triggers_riser(
    high_energy_frames: List[float],
    clip_duration_ms: int,
    pre_roll_ms: int = 500,
) -> List[SFXTrigger]:
    """
    Compute Riser SFX triggers for tension-building frames
    immediately preceding major focus reveals.

    Riser is triggered underneath preceding lead-in frames,
    building tension before the big reveal.
    """
    triggers: List[SFXTrigger] = []

    # Sort frames and find major reveal points
    # Major reveals are typically at the end of a significant phrase or
    # at the last word of a group
    sorted_frames = sorted(high_energy_frames)

    for frame_sec in sorted_frames:
        frame_ms = frame_sec * 1000

        # Only trigger if within clip duration and has pre-roll room
        if frame_ms > pre_roll_ms and frame_ms < clip_duration_ms - pre_roll_ms:
            # Trigger at frame - pre_roll_ms (the build-up starts here)
            riser_start_ms = frame_ms - pre_roll_ms

            triggers.append(SFXTrigger(
                category=SFXCategory.RISER,
                trigger_ms=riser_start_ms,
                description=f"Riser build-up preceding reveal at {frame_sec:.2f}s"
            ))

    return triggers


def generate_sfx_cue_markup(
    triggers: List[SFXTrigger],
) -> str:
    """
    Generate ASS effect markup for sound effect cues.

    In ASS, we can use the Effect field to trigger expressions
    that reference external audio. This function generates
    structured markup that the video pipeline can process.
    """
    marker_parts: List[str] = []

    for trigger in triggers:
        marker = f"\\sfx_{trigger.category.value}@{trigger.trigger_ms:.0f}ms"
        marker_parts.append(marker)

    return ''.join(marker_parts)


def validate_sfx_trigger(
    trigger: SFXTrigger,
    clip_duration_ms: int,
) -> bool:
    """
    Validate that an SFX trigger is within valid clip bounds
    and has proper parameters.
    """
    if trigger.trigger_ms < 0:
        return False

    if trigger.trigger_ms >= clip_duration_ms:
        return False

    if trigger.volume < 0.0 or trigger.volume > 2.0:
        return False

    return True