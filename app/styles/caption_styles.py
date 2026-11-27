# Caption style definitions for Max Clipper v8.1-FIX-8
STYLE_DEFINITIONS = {
  "hormozi": {
    "font": "Anton",
    "font_name": "Anton",
    "font_size": 96,
    "case": "uppercase",
    "base_color": "#FFFFFF",
    "active_color": "#FFD400",
    "emphasis_color": "#00FFFF",
    "animation": "pop-in",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 6,
    "shadow_color": "#000000",
    "shadow_offset": 2,
    "words_per_group": 2,
    "position_y_percent": 65,
    "safe_area": "platform",
    "highlight_mode": "active_word",
    "animation_easing": "cubic-bezier(0.4, 0, 0.2, 1)"
  },
  "beast": {
    "font": "Anton",
    "font_name": "Anton",
    "font_size": 96,
    "case": "uppercase",
    "base_color": "#FF0000",
    "active_color": "#FFFF00",
    "emphasis_color": "#00FF00",
    "animation": "bounce",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 6,
    "shadow_color": "#000000",
    "shadow_offset": 3,
    "words_per_group": 3,
    "position_y_percent": 68,
    "safe_area": "platform",
    "highlight_mode": "bounce_highlight",
    "animation_easing": "ease-out"
  },
  "karaoke": {
    "font": "Montserrat",
    "font_name": "Montserrat",
    "font_size": 80,
    "case": "sentence",
    "base_color": "#FFFFFF",
    "active_color": "#00FFFF",
    "emphasis_color": "#FF00FF",
    "animation": "progressive_fill",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 3,
    "shadow_color": "#000000",
    "shadow_offset": 2,
    "words_per_group": 2,
    "position_y_percent": 65,
    "safe_area": "platform",
    "highlight_mode": "karaoke_fill",
    "animation_easing": "linear"
  },
  "highlighter": {
    "font": "Poppins",
    "font_name": "Poppins",
    "font_size": 88,
    "case": "sentence",
    "base_color": "#FFFFFF",
    "active_color": "#FF0000",
    "emphasis_color": "#0000FF",
    "animation": "rounded_box",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 3,
    "shadow_color": "#000000",
    "shadow_offset": 2,
    "words_per_group": 2,
    "position_y_percent": 66,
    "safe_area": "platform",
    "highlight_mode": "box_highlight",
    "animation_easing": "ease-in-out"
  },
  "clean": {
    "font": "Inter",
    "font_name": "Inter",
    "font_size": 84,
    "case": "sentence",
    "base_color": "#FFFFFF",
    "active_color": "#CCCCCC",
    "emphasis_color": "#FFFFFF",
    "animation": "fade-in",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 2,
    "shadow_color": "#000000",
    "shadow_offset": 1,
    "words_per_group": 3,
    "position_y_percent": 65,
    "safe_area": "platform",
    "highlight_mode": "fade_highlight",
    "animation_easing": "ease-out"
  },
  "maxclipper": {
    "font": "Montserrat ExtraBold",
    "font_name": "Montserrat ExtraBold",
    "font_size": 90,
    "case": "uppercase",
    "base_color": "#00FFFF",
    "active_color": "#FF9F43",
    "emphasis_color": "#FF6B6B",
    "animation": "pop-in",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 6,
    "shadow_color": "#000000",
    "shadow_offset": 2,
    "words_per_group": 2,
    "position_y_percent": 65,
    "safe_area": "platform",
    "highlight_mode": "active_word",
    "animation_easing": "cubic-bezier(0.4, 0, 0.2, 1)"
  },
  "minimalist": {
    "font": "Inter",
    "font_name": "Inter",
    "font_size": 72,
    "case": "sentence",
    "base_color": "#FFFFFF",
    "active_color": "#FFFFFF",
    "emphasis_color": "#FF9F43",
    "animation": "fade-in",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 1,
    "shadow_color": "#000000",
    "shadow_offset": 1,
    "words_per_group": 2,
    "position_y_percent": 65,
    "safe_area": "platform",
    "highlight_mode": "minimal_highlight",
    "animation_easing": "ease-out"
  }
}

# Legacy style ID migration table
# Maps old UI style IDs to current style definitions.
# "none" maps to captions-off (no subtitles).
LEGACY_STYLE_MIGRATION = {
    "pop-bold": "maxclipper",
    "neon-night": "hormozi",
    "comic-burst": "highlighter",
    "heavy-impact": "beast",
    "slim-tall": "minimalist",
    "clean-lowercase": "clean",
    "karaoke-glow": "karaoke",
    "none": "off",  # disables subtitles
}

def migrate_style_id(style_id: str) -> str:
    """Map a legacy style ID to the current style system.
    
    Args:
        style_id: The legacy style ID from the UI.
        
    Returns:
        The current style id, or "clean" as fallback.
    """
    if style_id in LEGACY_STYLE_MIGRATION:
        new_id = LEGACY_STYLE_MIGRATION[style_id]
        # Log the migration
        import logging
        _logger = logging.getLogger("maxclipper.style_migration")
        if new_id == "off":
            _logger.info(f"Legacy style '{style_id}' mapped to 'off' (no subtitles)")
        else:
            _logger.info(f"Legacy style '{style_id}' migrated to '{new_id}'")
        return new_id
    # Unknown ID: default to 'clean' and log warning
    import logging
    _logger = logging.getLogger("maxclipper.style_migration")
    _logger.warning(f"Unknown style ID '{style_id}', defaulting to 'clean'")
    return "clean"

# Make STYLES an alias for _STYLES (so that code that still references the
# old module-level dirs should still work via the platformdirs versions).
STYLES = _STYLES = STYLE_DEFINITIONS
