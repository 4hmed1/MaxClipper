"""CaptionKit - Aesthetic caption rendering modules for MaxClipper v8.

Provides modular components for:
- Audio processing and feature extraction
- Niche/classification of content themes
- Word grouping and 2-line stacking
- ASS color format conversion (&HBBGGRR)
- Motion/animation presets
- SFX dispatch at word onset
- Full pipeline integration

All modules use &HBBGGRR ASS color format only.
No KineticViral branding. Font sizes clamped to 5-7% PlayResY.
"""

from app.captions.track import (
    generate_ass_events,
    generate_ass_from_words,
    caption_track_from_json3,
    caption_track_from_words,
    make_monotonic,
    group_words,
    clean_word_text,
    parse_youtube_json3,
    hex_color_to_ass,
    format_ass_time,
    collapse_stutters,
    _normalize_word,
    clamp_to_clip_bounds,
    fill_gaps,
    Word,
    CaptionGroup,
)

__all__ = [
    "generate_ass_events",
    "generate_ass_from_words",
    "caption_track_from_json3",
    "caption_track_from_words",
    "make_monotonic",
    "group_words",
    "clean_word_text",
    "parse_youtube_json3",
    "hex_color_to_ass",
    "format_ass_time",
    "collapse_stutters",
    "Word",
    "CaptionGroup",
]