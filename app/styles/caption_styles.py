# Caption style definitions for Max Clipper v8.1-FIX-9
STYLE_DEFINITIONS = {
  "bold_pop": {
    "font": "Montserrat ExtraBold",
    "font_name": "Montserrat ExtraBold",
    "font_size": 112,
    "case": "uppercase",
    "base_color": "#FFFFFF",
    "active_color": "#FFFF00",
    "emphasis_color": "#FFFF00",
    "animation": "pop-in",
    "animation_duration_ms": 120,
    "stroke_color": "#000000",
    "stroke_width": 10,
    "shadow_color": "#000000",
    "shadow_offset": 8,
    "words_per_group": 1,
    "position_y_percent": 65,
    "safe_area": "platform",
    "highlight_mode": "active_word",
    "animation_easing": "cubic-bezier(0.12, 0, 0.39, 0)"
  },
  "editorial": {
    "font": "Montserrat ExtraBold",
    "font_name": "Montserrat ExtraBold",
    "font_size": 140,
    "case": "uppercase",
    "base_color": "#FFFFFF",
    "active_color": "#FF6B6B",
    "emphasis_color": "#FF6B6B",
    "animation": "fly-in",
    "animation_duration_ms": 120,
    "stroke_color": "#000000",
    "stroke_width": 2,
    "shadow_color": "#000000",
    "shadow_offset": 4,
    "words_per_group": 3,
    "position_y_percent": 65,
    "safe_area": "platform",
    "highlight_mode": "impact_word",
    "animation_easing": "ease-out"
  },
  "karaoke": {
    "font": "Inter",
    "font_name": "Inter",
    "font_size": 84,
    "case": "sentence",
    "base_color": "#FFFFFF",
    "active_color": "#00FFFF",
    "emphasis_color": "#00FFFF",
    "animation": "progressive_fill",
    "animation_duration_ms": 80,
    "stroke_color": "#000000",
    "stroke_width": 2,
    "shadow_color": "#000000",
    "shadow_offset": 2,
    "words_per_group": 8,
    "position_y_percent": 75,
    "safe_area": "platform",
    "highlight_mode": "karaoke_fill",
    "animation_easing": "linear"
  }
}

# Legacy style ID migration table
LEGACY_STYLE_MIGRATION = {
    "pop-bold": "bold_pop",
    "neon-night": "bold_pop",
    "comic-burst": "bold_pop",
    "heavy-impact": "bold_pop",
    "slim-tall": "editorial",
    "clean-lowercase": "karaoke",
    "karaoke-glow": "karaoke",
    "none": "off",
    "hormozi": "bold_pop",
    "beast": "bold_pop",
    "highlighter": "bold_pop",
    "clean": "karaoke",
    "maxclipper": "bold_pop",
    "minimalist": "editorial"
}

def migrate_style_id(style_id: str) -> str:
    if style_id in LEGACY_STYLE_MIGRATION:
        return LEGACY_STYLE_MIGRATION[style_id]
    return "bold_pop"

STYLES = _STYLES = STYLE_DEFINITIONS
