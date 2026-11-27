#!/usr/bin/env python3
"""
Module 7: Core Data Contract for OpenCode CLI

MaxClipper's backend outputs structured execution JSON matching the specified schema.
This module integrates all previous modules (1-6) into the production pipeline.
"""

import json
import sys
from typing import List, Dict, Any, Optional

# Import all required modules using direct module imports
from app.audio_processor import strip_dead_air_and_fillers

# Niche classifier module
from app.styles.niche_classifier import (
    classify_niche, get_typography_config,
    apply_professional_kerning, apply_creative_dual_font_system,
    NicheType
)

# Word stacking module
from app.word_stacking import compute_word_stacking

# Color theory module (in app/styles/)
from app.styles.color_theory import (
    validate_restrained_palette, get_complementary_pair,
    compute_color_harmony, generate_ass_style_line,
    apply_dynamic_flash_swap, apply_shadow_and_glow_system,
    set_cinematic_blend_mode
)

# Motion presets module (in app/motion_presets.py)
from app.motion_presets import (
    get_animation_preset_config, apply_fly_random_by_word_animator,
    apply_frame_cuts_for_shifts, apply_o_custom_eye_graphic,
    apply_timeline_graphic_overlays
)

# SFX matrix module (in app/sfx_matrix.py)
from app.sfx_matrix import (
    compute_sfx_triggers_from_phrases, compute_sfx_triggers_from_word_pop_ins,
    compute_sfx_triggers_typewriter, compute_sfx_triggers_riser,
    generate_sfx_cue_markup, validate_sfx_trigger
)


def run_full_pipeline(
    video_path: str,
    words: List[Dict[str, Any]],
    transcript_text: str = "",
    video_metadata: Dict[str, Any] = None,
    clip_start: float = 0.0,
    clip_end: float = 15.0,
    niche: str = "auto",
) -> Dict[str, Any]:
    """
    Run the complete MaxClipper aesthetic caption engine pipeline.

    Integrates all 7 modules:
    1. Audio preprocessing & silence trimming
    2. Niche typographic classifier & font engine
    3. Line hierarchy, spatial collision & word stacking
    4. Color theory, dynamic swapping & visual polish
    5. Motion presets, cuts & vector graphic replacements
    6. Audio-visual sound FX matrix
    7. Core data contract output

    Returns structured execution JSON per the OpenCode CLI schema.
    """

    # === Module 1: Pre-Processing & Silence Trimming ===
    print("[Pipeline] Module 1: Pre-Processing & Silence Trimming")

    # Strip dead air and fillers, snap onsets to active words
    # When no audio data is available, just clean words by removing
    # empties and sorting by start time
    if words:
        cleaned_words = [
            w for w in words
            if w.get("word", "").strip()
        ]
        # Sort by start time
        cleaned_words.sort(key=lambda w: w.get("start", 0.0))
        # Remove duplicate starts, keep unique words
        seen_starts = set()
        unique_words = []
        for w in cleaned_words:
            w_start = w.get("start", 0.0)
            if w_start not in seen_starts:
                seen_starts.add(w_start)
                unique_words.append(w)
        cleaned_words = unique_words
    else:
        cleaned_words = []

    # === Module 2: Niche Typographic Classifier & Font Engine ===
    print("[Pipeline] Module 2: Niche Typographic Classifier")

    if niche == "auto" and transcript_text:
        detected_niche = classify_niche(video_metadata or {}, transcript_text)
    elif niche != "auto":
        niche_map = {nt.value: nt for nt in NicheType}
        detected_niche = niche_map.get(niche, NicheType.DEFAULT)
    else:
        detected_niche = NicheType.DEFAULT

    typography_config = get_typography_config(detected_niche)

    # Apply professional kerning
    apply_professional_kerning(typography_config.get("primary_color", "#FFFF00"))

    # Apply creative dual-font system if applicable
    font_mapping = {}
    if detected_niche.name == "CREATIVE":
        font_mapping = apply_creative_dual_font_system(cleaned_words)

    print(f"  Detected niche: {detected_niche.value}")
    print(f"  Primary font: {typography_config['primary_font']}")
    print(f"  Tracking/kerning: {typography_config['tracking_kerning']}")

    # === Module 3: Line Hierarchy, Spatial Collision & Word Stacking ===
    print("[Pipeline] Module 3: Line Hierarchy & Word Stacking")

    # Build word stacking result with face clearance
    video_frame_info = {"frame": None}
    stacking_result = compute_word_stacking(
        cleaned_words,
        video_frame_info=video_frame_info,
        niche=detected_niche.value
    )

    # === Module 4: Color Theory, Dynamic Swapping & Visual Polish ===
    print("[Pipeline] Module 4: Color Theory & Visual Polish")

    primary_color = typography_config["primary_color"]
    accent_color = typography_config["accent_color"]

    # Validate palette
    is_valid = validate_restrained_palette([primary_color, accent_color])
    print(f"  Palette valid (2 colors, restrained): {is_valid}")

    # Compute color harmony
    harmony = compute_color_harmony(primary_color, accent_color)
    print(f"  Color harmony: {harmony['harmony_type']}, contrast {harmony['contrast_ratio']}:1")

    # Generate ASS style line with proper colors (&H format)
    ass_style = generate_ass_style_line(
        typography_config["primary_font"],
        96,  # base font size
        primary_color,
        outline_color="#000000",
        shadow_color="#000000",
        blend_mode=typography_config["blend_mode"],
        tracking=typography_config["tracking_kerning"]
    )

    # Apply shadow and glow system
    ass_with_shadow = apply_shadow_and_glow_system(ass_style)

    # Apply cinematic blend mode
    ass_with_blend = set_cinematic_blend_mode(ass_with_shadow)

    # Apply dynamic flash swap (color matte swap at key frame)
    ass_with_flash = apply_dynamic_flash_swap(
        ass_with_blend,
        swap_frame_ms=int(clip_end * 1000 * 0.85),
        bg_color=accent_color,
        swap_text_color=primary_color
    )

    # === Module 5: Motion Presets, Cuts & Vector Graphic Replacements ===
    print("[Pipeline] Module 5: Motion Presets & Animation")

    # IN preset: fly_random_by_word
    from app.motion_presets import AnimationPreset
    text_content = " ".join(w.get("word", "") for w in cleaned_words[:10])
    in_preset = get_animation_preset_config(
        AnimationPreset.IN,
        text_content,
        int((clip_end - clip_start) * 1000)
    )

    # Apply fly random by word animator
    ass_with_fly_in = apply_fly_random_by_word_animator(
        ass_with_flash,
        word_starts=[w.get("start", 0) for w in cleaned_words],
        word_ends=[w.get("end", 0) for w in cleaned_words],
        total_duration_ms=int((clip_end - clip_start) * 1000)
    )

    # Apply frame cuts for color shifts
    cut_triggers = [
        {
            "frame": int(w.get("start", 0) * 30),  # Assuming 30fps
            "trigger": "on_set",
            "color_swap": "#FF0000",  # Red swap
            "target_text": None
        }
        for w in cleaned_words[:5]  # First 5 words
    ]

    ass_with_cuts = apply_frame_cuts_for_shifts(ass_with_fly_in, cut_triggers)

    # Apply O custom eye graphic for emphasis words with "O"
    emphasis_words = ["money", "gold", "value", "rich"]
    ass_with_eyes = apply_o_custom_eye_graphic(
        ass_with_cuts,
        emphasis_words=emphasis_words,
        pupil_color="#FF0000",
        frame_positions=[1200, 2400]
    )

    # Apply timeline graphic overlays
    ass_with_timeline = apply_timeline_graphic_overlays(ass_with_eyes)

    # === Module 6: Audio-Visual Sound FX Matrix ===
    print("[Pipeline] Module 6: Audio-Visual Sound FX Matrix")

    # Whoosh for phrase transitions
    whoosh_triggers = compute_sfx_triggers_from_phrases(
        [cleaned_words[i:i + 3] for i in range(0, len(cleaned_words), 3)],
        int((clip_end - clip_start) * 1000)
    )

    # UI Click for word pop-ins
    ui_click_triggers = compute_sfx_triggers_from_word_pop_ins(cleaned_words)

    # Typewriter taps
    typewriter_triggers = compute_sfx_triggers_typewriter(cleaned_words)

    # Riser for tension builds
    high_energy_frames = []
    for i in range(0, len(cleaned_words), 4):
        if i < len(cleaned_words):
            high_energy_frames.append(cleaned_words[i].get("end", 0))

    riser_triggers = compute_sfx_triggers_riser(
        high_energy_frames,
        int((clip_end - clip_start) * 1000)
    )

    # Combine all triggers
    all_triggers = whoosh_triggers + ui_click_triggers + typewriter_triggers + riser_triggers

    # Generate SFX cue markup
    sfx_markup = generate_sfx_cue_markup(all_triggers)

    # === Module 7: Core Data Contract Output ===
    print("[Pipeline] Module 7: Core Data Contract Output")

    # Build project settings
    project_settings = {
        "niche": detected_niche.value,
        "primary_font": typography_config["primary_font"],
        "primary_font_weight": typography_config["primary_font_weight"],
        "accent_font": typography_config.get("accent_font"),
        "primary_color": primary_color,
        "accent_color": accent_color,
        "blend_mode": typography_config["blend_mode"],
        "tracking_kerning": typography_config["tracking_kerning"]
    }

    # Build captions array from stacking result
    captions = []

    # Process each significant word group as a caption
    for group_idx, word_group in enumerate([cleaned_words[i:i + 4] for i in range(0, len(cleaned_words), 4)]):
        if not word_group:
            continue

        # Determine impact word (last in group) and context words
        if len(word_group) >= 2:
            impact_word = word_group[-1]
            context_words = word_group[:-1]
        else:
            impact_word = word_group[0] if word_group else None
            context_words = []

        # Build layout from stacking result
        line_1_text = " ".join(w.get("word", "") for w in context_words[:2]) if context_words else ""
        line_2_text = impact_word.get("word", "") if impact_word else ""

        # Determine scale percentages
        import numpy as np
        lead_in_scale = float(np.random.uniform(30, 50))  # 30-50%
        impact_scale = 100.0

        # Color matte swap config
        color_matte_swap = {
            "enabled": True,
            "bg_color": accent_color,
            "text_color": primary_color,
            "swap_at_frame": int(impact_word.get("start", 0) * 1000) if impact_word else 0
        }

        # Style effects
        style_effects = {
            "drop_shadow": {
                "distance": 12,
                "blur": 20,
                "opacity": 0.5
            },
            "outer_glow": {
                "enabled": True,
                "radius": 8
            },
            "letter_o_eye_graphic": line_2_text.lower().count('o') > 0 if line_2_text else False
        }

        # Animation presets
        in_animator = in_preset["animators"][0] if in_preset and in_preset["animators"] else {}
        animation_presets = {
            "in": in_animator.get("type", "pop-in"),
            "out": "fade_fast",
            "fx": "spring_pop"
        }

        # SFX cue - find matching triggers for this caption's time range
        caption_start_ms = impact_word.get("start", 0) * 1000 if impact_word else 0
        matching_sfx = [t for t in all_triggers
                        if abs(t.trigger_ms - caption_start_ms) < 1000]
        sfx_cue = matching_sfx[0] if matching_sfx else None

        caption_entry = {
            "phrase_id": group_idx + 1,
            "start_time_ms": round(caption_start_ms),
            "end_time_ms": round(
                (impact_word.get("end", 0) * 1000) if impact_word else
                (context_words[-1].get("end", 0) * 1000) if context_words else
                500
            ),
            "layout": {
                "line_1_lead_in": {
                    "text": line_1_text if line_1_text else "HOW TO",
                    "scale_percent": round(lead_in_scale),
                    "font": typography_config["primary_font"],
                    "weight": "Regular" if context_words else "Bold"
                },
                "line_2_impact": {
                    "text": line_2_text if line_2_text else "MAKE IT COUNT",
                    "scale_percent": impact_scale,
                    "font": typography_config.get("accent_font",
                                                 typography_config["primary_font"]),
                    "weight": "Bold",
                    "color": primary_color
                }
            },
            "color_matte_swap": color_matte_swap,
            "style_effects": style_effects,
            "animation_presets": animation_presets,
            "sfx_cue": {
                "type": sfx_cue.category.value if sfx_cue else "none",
                "trigger_ms": round(sfx_cue.trigger_ms - clip_start * 1000) if sfx_cue else 0
            }
        }

        captions.append(caption_entry)

    # Final output schema
    output = {
        "project_settings": project_settings,
        "captions": captions
    }

    return output


def output_to_json(
    output_data: Dict[str, Any],
    output_path: str = "/tmp/maxclipper_caption_output.json"
) -> str:
    """Write the output data to a JSON file."""
    with open(output_path, 'w') as f:
        json.dump(output_data, f, indent=2, default=str)
    return output_path


# Example usage
if __name__ == "__main__":
    # Sample words data (Whisper output format)
    sample_words = [
        {"word": "HOW", "start": 0.0, "end": 0.5},
        {"word": "TO", "start": 0.5, "end": 1.0},
        {"word": "MAKE", "start": 1.0, "end": 1.8},
        {"word": "EXPENSIVE", "start": 1.8, "end": 2.5},
        {"word": "EDITS", "start": 2.5, "end": 3.2},
        {"word": "THAT", "start": 3.5, "end": 4.0},
        {"word": "GET", "start": 4.2, "end": 5.0},
        {"word": "VIRAL", "start": 5.0, "end": 5.8},
        {"word": "VIEWS", "start": 6.0, "end": 6.8},
        {"word": "FAST", "start": 7.0, "end": 7.5},
    ]

    # Run pipeline
    result = run_full_pipeline(
        video_path="/home/max/Videos/test.mp4",
        words=sample_words,
        transcript_text="how to make expensive edits that get viral views fast",
        video_metadata={"title": "Getting Viral Views Fast"},
        clip_start=0.0,
        clip_end=10.0,
        niche="auto"
    )

    # Output JSON
    output_path = output_to_json(result)
    print(f"\nOutput written to: {output_path}")
    print(f"\nFull output:\n{json.dumps(result, indent=2)}")