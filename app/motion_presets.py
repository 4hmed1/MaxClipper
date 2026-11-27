#!/usr/bin/env python3
"""
Module 5: Motion Presets, Cuts & Vector Graphic Replacements

Modular preset system (IN/OUT/FX), fly-random word animators, frame cuts
for number/color shifts, "O" custom eye graphic engine, and timeline overlays.
"""

from enum import Enum
import typing
from enum import Enum
import enum


class AnimationPreset(Enum):
    """Available animation preset types."""
    IN = "in"       # Entrance animators at start frame
    OUT = "out"     # Exit animators at end frame
    FX = "fx"       # Persistent motion effects across duration


class FlyMode(enum.Enum):
    """Fly random modes."""
    BY_WORD = "by_word"   # Fly random set to step word-by-word
    BY_LETTER = "by_letter"  # Fly random letter-by-letter (default)


class CutTrigger(enum.Enum):
    """Frame cut trigger conditions."""
    ON_SET = "on_set"          # At exact onset frame
    ON_END = "on_end"          # At exact end frame
    ON_BEAT = "on_beat"        # At audio beat/transient


def get_animation_preset_config(
    preset_type: AnimationPreset,
    text_content: str,
    duration_ms: int,
) -> Dict[str, Any]:
    """
    Generate modular preset configuration for IN/OUT/FX motion.
    
    Args:
        preset_type: IN, OUT, or FX preset
        text_content: The text to animate
        duration_ms: Total duration in milliseconds
    
    Returns:
        Dict with animator parameters
    """
    config: Dict[str, Any] = {
        "preset_type": preset_type.value,
        "duration_ms": duration_ms,
        "animators": [],
    }
    
    if preset_type == AnimationPreset.IN:
        # IN Preset: word-by-word pop-ins at start frame
        config["animators"] = [
            {
                "type": "fly_random_by_word",
                "mode": FlyMode.BY_WORD.value,
                "start_delay_ms": 0,
                "spacing_ms": max(20, duration_ms // max(len(text_content.split()), 1)),
                "easing": "cubic-out",
            }
        ]
    elif preset_type == AnimationPreset.OUT:
        # OUT Preset: exit animators at end frame
        config["animators"] = [
            {
                "type": "fade_fast",
                "mode": "word_by_word",
                "start_delay_ms": duration_ms - 200,
                "duration_ms": 200,
                "easing": "linear",
            }
        ]
    elif preset_type == AnimationPreset.FX:
        # FX Preset: persistent motion across entire duration
        config["animators"] = [
            {
                "type": "spring_pop",
                "mode": "continuous",
                "amplitude": 0.15,
                "frequency": 1.0,
                "damping": 0.8,
            }
        ]
    
    return config


def apply_fly_random_by_word_animator(
    ass_content: str,
    word_starts: List[float],
    word_ends: List[float],
    total_duration_ms: int,
    easing: str = "cubic-out",
) -> str:
    """
    Configure text animators to Fly Random set to step word-by-word
    rather than letter-by-letter.
    
    Creates the effect where each word flies in independently,
    one word at a time, creating a cascading reveal.
    """
    import re
    
    lines = ass_content.split('\n')
    modified_lines = []
    
    # Build the animation effect string
    # ASS uses \\an for alignment and \\t for transitions
    # For fly random by word, we use per-word \\t transitions
    
    for i, line in enumerate(lines):
        if line.startswith('Dialogue:'):
            parts = line.split(',')
            if len(parts) >= 9:  # Has effect field
                # parts[8] is the Effect field
                # Build per-word transition tags
                text_part = parts[8] if len(parts) > 8 else ""
                
                # Extract the actual text (last part after comma)
                # Actually in ASS Dialogue: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
                # So parts[8] = Effect, parts[9] = Text
                text = parts[9] if len(parts) > 9 else ""
                
                # Build word-by-word fly-in effect
                words = re.findall(r'{\\[^}]+}', text)  # Find all ASS tags
                clean_text = re.sub(r'{\\[^}]+}', '', text)  # Remove tags for word splitting
                
                word_list = clean_text.split()
                
                if word_list and i == 0:  # Apply to first dialogue line
                    # Create per-word \\t (transition) effects
                    word_effects = []
                    for j, word in enumerate(word_list):
                        # Calculate start time for this word
                        word_start_ratio = j / max(len(word_list), 1)
                        word_start_ms = int(word_start_ratio * total_duration_ms)
                        word_duration_ms = max(100, total_duration_ms // max(len(word_list), 1))
                        
                        # ASS transition format: \\t<time>,<easing>,<style_in>
                        # For fly random, we shift each word into position
                        effect_tag = f"\\t{word_start_ms},{easing},\\fscx0\\fscy100\\fscx100\\fscy100"
                        word_effects.append(effect_tag)
                    
                    # Replace the effect field with word-by-word fly-in
                    new_effect = ','.join(word_effects[:5])  # Limit to first 5 for readability
                    parts[8] = new_effect
                    
                    # Reconstruct the line
                    modified_line = ','.join(parts[:9]) + ',' + text
                    # Actually, we need to handle the text properly
                    modified_lines.append(','.join(parts[:9]) + '}' + text if not text.startswith('{') else line)
                else:
                    modified_lines.append(line)
        else:
            modified_lines.append(line)
    
    return '\n'.join(modified_lines)


def apply_frame_cuts_for_shifts(
    ass_content: str,
    cut_triggers: List[Dict[str, Any]],
) -> str:
    """
    Add hard layer cuts at exact frame numbers or highlight words spoken,
    instantaneously swapping fill colors (e.g., to Red) to create snappy
    engagement.
    
    Each trigger dict should have:
    - "frame": int, exact frame number
    - "trigger": "on_set"|"on_end"|"on_beat"
    - "color_swap": hex color to swap to (e.g., "#FF0000" for Red)
    - "target_text": optional regex to match text to swap
    """
    import re
    
    lines = ass_content.split('\n')
    modified_lines = []
    
    # Parse cut triggers and apply to dialogue lines
    cuts_sorted = sorted(cut_triggers, key=lambda c: c.get("frame", 0))
    
    for line in lines:
        if line.startswith('Dialogue:'):
            parts = line.split(',')
            if len(parts) >= 3:
                try:
                    # Parse start time from ASS line
                    start_str = parts[2].strip()
                    # Parse ASS time format: 0:00:00.00
                    start_secs = parse_ass_time_to_seconds(start_str)
                    
                    # Check if any cut trigger matches this frame/time
                    for trigger in cuts_sorted:
                        trigger_frame = trigger.get("frame", 0)
                        # Convert frame to approximate time (assuming 30fps)
                        trigger_time_ms = int(trigger_frame / 30 * 1000)
                        
                        if abs(start_secs * 1000 - trigger_time_ms) < 50:  # Within 50ms
                            # Apply color swap
                            color = trigger.get("color_swap", "#FF0000")
                            target_text = trigger.get("target_text", "")
                            
                            # Modify the text color tags in this line
                            # Look for \\c tags and potentially swap color
                            if target_text:
                                # Check if target text pattern is in this line
                                if re.search(re.escape(target_text), line):
                                    # Swap colors - replace \\c&HFFFFFF\\ with \\c&HFF0000\\
                                    line = re.sub(
                                        r'\\c&H[0-9A-Fa-f]{6}&',
                                        f'\\\\c&{color[1:]}&',
                                        line,
                                        count=1
                                    )
                            else:
                                # General color swap at this trigger point
                                line = re.sub(
                                    r'\\c&H[0-9A-Fa-f]{6}&',
                                    f'\\\\c&{color[1:]}&',
                                    line,
                                    count=1
                                )
                except (ValueError, IndexError):
                    pass  # Skip if can't parse time
                    
            modified_lines.append(line)
        else:
            modified_lines.append(line)
    
    return '\n'.join(modified_lines)


def parse_ass_time_to_seconds(time_str: str) -> float:
    """Parse ASS time string to seconds."""
    import re
    time_str = time_str.strip()
    parts = time_str.split(':')
    
    if len(parts) == 3:
        # H:MM:SS.cs
        hours = int(parts[0])
        mins = int(parts[1])
        secs_parts = parts[2].split('.')
        secs = int(secs_parts[0])
        centis = int(secs_parts[1]) if len(secs_parts) > 1 else 0
        return hours * 3600 + mins * 60 + secs + centis / 100.0
    elif len(parts) == 2:
        # M:SS.cs
        mins_sec = parts[1].split('.')
        mins = int(parts[0])
        secs = int(mins_sec[0]) if len(mins_sec) > 0 else 0
        centis = int(mins_sec[1]) if len(mins_sec) > 1 else 0
        return mins * 60 + secs + centis / 100.0
    return 0.0


def apply_o_custom_eye_graphic(
    ass_content: str,
    emphasis_words: List[str] = None,
    pupil_color: str = "#FF0000",
    frame_positions: List[int] = None,
) -> str:
    """
    For key emphasis words containing the letter "O", generate vector shape
    overlays inside the counter-spaces of the "O".
    
    Creates two inner pupil circles (using font accent colors like Red)
    and keyframes their position properties with sharp speed graph peaks
    for realistic pupil darting.
    
    In ASS, we simulate this by:
    1. Marking which words contain "O" and should get eye graphics
    2. Adding specialized \\o (outline) tags or effect markers
    """
    import re
    
    if emphasis_words is None:
        emphasis_words = []
    
    if frame_positions is None:
        frame_positions = []
    
    lines = ass_content.split('\n')
    modified_lines = []
    
    for line in lines:
        if line.startswith('Dialogue:'):
            parts = line.split(',')
            if len(parts) >= 9:
                text = parts[9] if len(parts) > 9 else ""
                
                # Check if any emphasis word is in this text and contains "O"
                needs_eye_graphic = False
                for emphasis_word in emphasis_words:
                    if emphasis_word.lower() in text.lower() and 'o' in emphasis_word.lower():
                        needs_eye_graphic = True
                        break
                
                if needs_eye_graphic and frame_positions:
                    # Add eye graphic markers to the dialogue line
                    # ASS doesn't support true vector overlays inside characters,
                    # but we can mark the line and add positional effect tags
                    
                    # Add \\o1\\ etc. for outline effects that simulate pupils
                    # Or add effect markers for the rendering pipeline to process
                    
                    # Create pupil darting effect: quick position shifts
                    # Simulated with rapid scale/position transitions
                    eye_effect = f"\\eye_dart\\"  # Custom marker
                    
                    # Add to the effect field
                    if '\\Effect' in line or '\\effect' in line.lower():
                        # Insert eye effect before the text
                        # Find the position after the effect field
                        modified_line = re.sub(
                            r'(\\t[^,]*,?)*',
                            eye_effect,
                            line,
                            count=1
                        )
                        modified_lines.append(modified_line)
                    else:
                        # Add eye effect marker
                        parts[8] = parts.get(8, '') + eye_effect
                        modified_line = ','.join(parts[:9]) + ',' + parts[9] if len(parts) > 9 else line
                        modified_lines.append(modified_line)
                else:
                    modified_lines.append(line)
        else:
            modified_lines.append(line)
    
    return '\n'.join(modified_lines)


def apply_timeline_graphic_overlays(
    ass_content: str,
    brand_color_1: str = "#FF0000",
    brand_color_2: str = "#FFFF00",
    timeline_y_position: float = 0.75,
) -> str:
    """
    Construct custom UI elements: three rounded brand-colored rectangles
    split by a central timeline line, with blending mode adjustments on
    the middle box to mimic a modern video player UI.
    
    In practice, these would be After Effects/DaVinci Resolve overlays,
    but we mark the ASS content for processing.
    """
    import re
    
    # This function marks the ASS content for timeline graphic overlays
    # The actual graphics would be composited in the video editor
    
    lines = ass_content.split('\n')
    modified_lines = []
    
    # Add a marker line indicating timeline overlay should be applied
    has_timeline_marker = False
    
    for line in lines:
        if line.startswith('Dialogue:') and not has_timeline_marker:
            # Add timeline overlay marker after the dialogue text
            # The actual rectangle graphics are added by the video composition pipeline
            parts = line.split(',')
            if len(parts) >= 10:
                # Mark that timeline overlay should be applied
                # by appending a custom effect marker
                eye_marker = "\\timeline_overlay("
                current_effect = parts[8] if len(parts) > 8 else ""
                parts[8] = current_effect + eye_marker
                modified_line = ','.join(parts[:9]) + ',' + parts[9] + eye_marker + ")" if len(parts) > 9 else line
                modified_lines.append(modified_line)
                has_timeline_marker = True
            else:
                modified_lines.append(line)
        else:
            modified_lines.append(line)
    
    # If no dialogue line found, add marker at end
    if not has_timeline_marker:
        modified_lines.append("\\timeline_overlay(")
    
    modified_lines.append('')  # Trailing newline
    
    return '\n'.join(modified_lines)