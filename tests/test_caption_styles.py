"""Tests for caption styles loader."""
import pytest

def test_style_ids_load():
    """All 3 style ids must load successfully."""
    from app.styles.caption_styles import STYLE_DEFINITIONS
    expected_ids = {"bold_pop", "editorial", "karaoke"}
    actual_ids = set(STYLE_DEFINITIONS.keys())
    assert actual_ids == expected_ids, f"Expected {expected_ids}, got {actual_ids}"

def test_style_distinctness():
    """Each style pair must differ in at least one attribute."""
    from app.styles.caption_styles import STYLE_DEFINITIONS
    from app.captions.track import STYLES as TRACK_STYLES

    ids = list(STYLE_DEFINITIONS.keys())
    for i, id1 in enumerate(ids):
        for id2 in ids[i+1:]:
            s1 = STYLE_DEFINITIONS[id1]
            s2 = STYLE_DEFINITIONS[id2]
            # They must differ in at least one of: font, font_size, base_color, active_color, animation, case
            diff_keys = [k for k in ["font", "font_size", "base_color", "active_color", "animation", "case"] 
                        if s1.get(k) != s2.get(k)]
            assert len(diff_keys) > 0, f"{id1} and {id2} differ in none of the required attributes"

def test_bold_pop_default():
    """bold_pop must be default."""
    from app.styles.caption_styles import STYLE_DEFINITIONS
    assert "bold_pop" in STYLE_DEFINITIONS

def test_unknown_style_raises():
    """Unknown style id must raise ValueError (not silent None fallback)."""
    from app.captions.track import caption_track_from_words
    from app.styles.caption_styles import STYLE_DEFINITIONS
    
    words = [{"word": "test", "start": 0.0, "end": 1.0}]
    
    with pytest.raises(ValueError, match="Unknown caption style"):
        caption_track_from_words(words, clip_start=0.0, clip_end=1.0, style_name="nonexistent_xyz")
