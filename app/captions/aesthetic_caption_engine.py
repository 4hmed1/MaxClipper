"""
Expensive Aesthetic Caption Engine for MaxClipper v2

Implements the "Expensive Aesthetic Caption Edit" framework as specified:
- Typography & Niche Selection
- Spatial Hierarchy & Word Stacking
- Color Palette & Dynamic Swapping
- Positioning & Composition
- Depth, Blending & Shadows
- Animation Presets & Motion
- Sound Design Cues (SFX Sync)

Outputs structured JSON containing:
- phrase_text
- font_family & font_weight (Primary vs. Serif Accent)
- scale_matrix (per word: scale, kerning, line_index)
- color_hex & bg_mat_swap_trigger (boolean)
- blend_mode ('normal' | 'difference')
- shadow_and_glow_params
- sfx_cue ('whoosh' | 'click' | 'typing' | 'riser')
"""

import re
from typing import List, Dict, Any, Optional, Tuple

# ---------------------------------------------------------------------------
# Unified style definitions from app/styles/caption_styles.py
# ---------------------------------------------------------------------------
from app.styles.caption_styles import STYLE_DEFINITIONS as STYLES


# ---------------------------------------------------------------------------
# Types / Data carriers
# ---------------------------------------------------------------------------

class ScaleMatrix:
    """Per-word scale, kerning, and line index."""
    __slots__ = ('scale', 'kerning', 'line_index')

    def __init__(self, scale: float, kerning: int, line_index: int):
        self.scale = scale
        self.kerning = kerning
        self.line_index = line_index


class ShadowGlowParams:
    """Drop shadow and outer glow parameters."""
    __slots__ = ('distance', 'blur', 'opacity', 'glow')

    def __init__(self, distance: int, blur: int, opacity: int, glow: bool):
        self.distance = distance   # 10-15px
        self.blur = blur          # 20px
        self.opacity = opacity    # 40-60%
        self.glow = glow          # subtle outer glow


class AestheticCaptionOutput:
    """Structured output matching the specification."""
    __slots__ = (
        'phrase_text', 'font_family', 'font_weight',
        'scale_matrix', 'color_hex', 'bg_mat_swap_trigger',
        'blend_mode', 'shadow_and_glow_params', 'sfx_cue'
    )

    def __init__(
        self,
        phrase_text: str,
        font_family: str,
        font_weight: str,
        scale_matrix: ScaleMatrix,
        color_hex: str,
        bg_mat_swap_trigger: bool,
        blend_mode: str,
        shadow_and_glow_params: ShadowGlowParams,
        sfx_cue: str,
    ):
        self.phrase_text = phrase_text
        self.font_family = font_family
        self.font_weight = font_weight
        self.scale_matrix = scale_matrix
        self.color_hex = color_hex
        self.bg_mat_swap_trigger = bg_mat_swap_trigger
        self.blend_mode = blend_mode
        self.shadow_and_glow_params = shadow_and_glow_params
        self.sfx_cue = sfx_cue

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phrase_text": self.phrase_text,
            "font_family": self.font_family,
            "font_weight": self.font_weight,
            "scale_matrix": {
                "scale": self.scale_matrix.scale,
                "kerning": self.scale_matrix.kerning,
                "line_index": self.scale_matrix.line_index,
            },
            "color_hex": self.color_hex,
            "bg_mat_swap_trigger": self.bg_mat_swap_trigger,
            "blend_mode": self.blend_mode,
            "shadow_and_glow_params": {
                "distance": self.shadow_and_glow_params.distance,
                "blur": self.shadow_and_glow_params.blur,
                "opacity": self.shadow_and_glow_params.opacity,
                "glow": self.shadow_and_glow_params.glow,
            },
            "sfx_cue": self.sfx_cue,
        }


# ---------------------------------------------------------------------------
# 1. TYPOGRAPHY & NICHE SELECTION
# ---------------------------------------------------------------------------

FINANCE_KEYWORDS = {
    'money', 'profit', 'invest', 'finance', 'stock', 'earning', 'budget', 'capital',
    'revenue', 'asset', 'liability', 'equity', 'dividend', 'ipo', 'valuation'
}

CREATIVE_KEYWORDS = {
    'art', 'creative', 'design', 'inspire', 'create', 'beauty', 'aesthetic',
    'visual', 'gallery', 'exhibit', 'sketch', 'paint'
}

EDUCATIONAL_KEYWORDS = {
    'learn', 'study', 'education', 'knowledge', 'teach', 'how', 'why',
    'tutorial', 'lesson', 'course', 'certificate', 'degree'
}


def determine_niche(word_texts: List[str]) -> str:
    """Determine content niche from word content to select typography."""
    if not word_texts:
        return "vlog"  # default

    texts_lower = " ".join(word_texts).lower()

    finance_score = sum(1 for kw in FINANCE_KEYWORDS if kw in texts_lower)
    creative_score = sum(1 for kw in CREATIVE_KEYWORDS if kw in texts_lower)
    educational_score = sum(1 for kw in EDUCATIONAL_KEYWORDS if kw in texts_lower)

    if educational_score >= finance_score and educational_score >= creative_score:
        return "educational"
    if finance_score >= creative_score:
        return "finance"
    return "creative"


def apply_typography_rules(niche: str, is_accent_word: bool = False) -> dict:
    """Apply typography rules based on niche and whether word is an accent word."""
    if niche == "finance" or niche == "educational":
        # Heavy, clean, bold Sans-Serif (e.g., Helvetica Neue, Inter, Montserrat) [2, 5]
        return {
            "font_family": "Montserrat",
            "font_weight": "Bold",
            "tracking": -30,  # tight letter-spacing for modern graphic look [2]
        }
    elif niche == "creative":
        if is_accent_word:
            # Bold Sans-Serif paired with elegant Serif Accent for key emotional words [5-7]
            return {
                "font_family": "Montserrat, Merriweather",  # Pairing [5-7]
                "font_weight": "Bold Italic",
                "tracking": -20
            }
        else:
            return {
                "font_family": "Montserrat",
                "font_weight": "Regular",
                "tracking": -20
            }
    else:
        # Default / vlog / artistic
        return {
            "font_family": "Montserrat",
            "font_weight": "SemiBold",
            "tracking": -25
        }


# ---------------------------------------------------------------------------
# 2. SPATIAL HIERARCHY & WORD STACKING
# ---------------------------------------------------------------------------

def split_into_micro_phrases(
    words_with_times: List[Dict[str, Any]],
    max_words_per_phrase: int = 5,
) -> List[Dict[str, Any]]:
    """
    Split sentences into 2-5 word micro-phrases [4, 7].

    Non-essential / Lead-in words: Small font size (30-40% scale), lighter font weight,
    placed on the top line [2].
    Core Impact Word: Enlarge to 100% scale, ultra-bold weight, positioned directly BELOW
    lead-in words [2, 7].
    Shorter framing text around the outside; lengthiest/impact text anchored in the center [7].
    """
    if not words_with_times:
        return []

    phrases = []
    current_phrase = []

    for i, w in enumerate(words_with_times):
        current_phrase.append(w)
        # Split when we hit max_words_per_group or at punctuation/pauses
        if len(current_phrase) >= max_words_per_phrase:
            phrases.append({
                "words": [ww.copy() if isinstance(ww, dict) else ww for ww in current_phrase],
                "text": " ".join([ww["word"] for ww in current_phrase]),
            })
            current_phrase = []

    # Don't forget remaining words
    if current_phrase:
        phrases.append({
            "words": current_phrase.copy() if current_phrase else [],
            "text": " ".join([ww["word"] for ww in current_phrase]),
        })

    return phrases


def determine_word_hierarchy(
    phrase_idx: int,
    word_idx: int,
    phrase: Dict[str, Any],
    is_accent_word: bool = False,
) -> dict:
    """
    Determine scale, position hierarchy for each word.

    Rules:
    - Non-essential / Lead-in words: Small font size (30-40% scale), lighter font weight,
      placed on the top line [2].
    - Core Impact Word: Enlarge to 100% scale, ultra-bold weight, positioned directly BELOW
      lead-in words [2, 7].
    - Sizing Rule: Shorter framing text around the outside; lengthiest/impact text anchored
      in the center [7].
    """
    phrase_words = phrase["words"]
    is_last_in_phrase = word_idx == len(phrase_words) - 1

    if word_idx == 0:
        # First word in phrase - could be lead-in or impact depending on position
        if is_last_in_phrase and phrase_idx > 0:
            # This could be the impact word in center (later phrases)
            return {
                "scale": 1.0,
                "font_weight": "UltraBold",
                "position": "center",
            }
        else:
            # Lead-in word at top
            return {
                "scale": 0.35,  # 30-40% scale
                "font_weight": "Light",
                "position": "top",
            }
    elif is_last_in_phrase:
        # Last word - could be impact word anchored in center
        return {
            "scale": 1.0,
            "font_weight": "UltraBold",
            "position": "center",
        }
    else:
        # Middle words
        return {
            "scale": 0.5,
            "font_weight": "Regular",
            "position": "center",
        }


# ---------------------------------------------------------------------------
# 3. COLOR PALETTE & DYNAMIC SWAPPING
# ---------------------------------------------------------------------------

def compute_color_palette(niche: str, is_accent: bool = False) -> dict:
    """
    Compute color palette with exactly 2 primary brand colors [6-8].

    Palette Constraint: Exactly 2 primary brand colors (e.g., Pure White/Yellow primary
    + Accent Red/Neon) [6-8]. Keep colors tasteful and low-saturation/less-vibrant [5, 8].

    Emphasis Trigger: Apply the accent color ONLY to key action/impact words [8, 9].
    """
    if niche == "finance":
        primary = "#FFFFFF"    # Pure White
        accent = "#FF4444"     # Accent Red (tasteful, lower saturation)
    elif niche == "educational":
        primary = "#FFFFFF"    # Pure White
        accent = "#4488FF"     # Calm Blue
    elif niche == "creative":
        primary = "#FFFF00"    # Yellow
        accent = "#FF66CC"     # Neon Magenta
    else:
        # Default vlog
        primary = "#FFFFFF"
        accent = "#FF6600"     # Orange accent

    # bg_mat_swap_trigger: only for high-energy emphasis words [7]
    bg_mat_swap_trigger = is_accent and len(str(is_accent)) > 0

    return {
        "primary": primary,
        "accent": accent,
        "bg_mat_swap_trigger": bg_mat_swap_trigger,
    }


# ---------------------------------------------------------------------------
# 4. BLEND MODE DETERMINATION
# ---------------------------------------------------------------------------

def determine_blend_mode(is_impact_word: bool = False) -> str:
    """
    For minimalist cinematic edits, enable 'Difference' blending mode [2].

    'difference' → render text semi-translucent over video footage
    'normal'   → standard opaque text
    """
    return "difference" if is_impact_word else "normal"


# ---------------------------------------------------------------------------
# 5. SFX CUE DETERMINATION
# ---------------------------------------------------------------------------

def determine_sfx_cue(word_importance: str, is_phrase_transition: bool = False) -> str:
    """
    Sound Design Cues (SFX Sync) [11]:

    - Typewriter / Click: Trigger on rapid letter/word pop-ins [2, 11].
    - Whoosh / Swipe: Trigger on phrase transitions or slide cuts [11].
    - Riser: Trigger before high-impact text reveals [11].
    """
    if is_phrase_transition:
        return "whoosh"  # on phrase transitions or slide cuts

    if word_importance == "high_impact":
        return "riser"  # before high-impact text reveals
    elif word_importance == "pop_in":
        return "typing"  # on rapid letter/word pop-ins
    else:
        return "click"  # default click


# ---------------------------------------------------------------------------
# 6. MAIN ENGINE: generate_aesthetic_captions
# ---------------------------------------------------------------------------

def generate_aesthetic_captions(
    words_with_times: List[Dict[str, Any]],
    style_name: str = "vibrant_gold",
) -> List[AestheticCaptionOutput]:
    """
    Generate Expensive Aesthetic Caption Edit framework output.

    Takes raw words with timing and outputs structured AestheticCaptionOutput objects
    containing all specified fields.

    Pipeline:
    1. Determine niche from word content
    2. Split into micro-phrases (2-5 words each)
    3. For each word: determine typography, hierarchy, color, blend mode, SFX
    4. Return list of structured outputs
    """

    if not words_with_times:
        return []

    # Step 1: Determine niche
    word_texts = [w.get("word", "") for w in words_with_times]
    niche = determine_niche(word_texts)

    # Step 2: Split into micro-phrases (2-5 words each)
    phrases = split_into_micro_phrases(words_with_times, max_words_per_phrase=5)

    results = []

    for phrase_idx, phrase in enumerate(phrases):
        phrase_words = phrase["words"]

        for word_idx, word_obj in enumerate(phrase_words):
            word_text = word_obj.get("word", "")
            word_start = word_obj.get("start", 0)
            word_end = word_obj.get("end", 0)

            # Determine if this is an accent/impact word
            # Rule: every other word, or words at hierarchy positions 1.0 scale / center
            is_accent_word = (word_idx % 2 == 0)  # simplified: alternating accent pattern

            # Step 3: Apply typography rules
            typography = apply_typography_rules(niche, is_accent_word)

            # Step 4: Determine hierarchy (scale, position)
            hierarchy = determine_word_hierarchy(
                phrase_idx, word_idx, phrase, is_accent_word
            )

            # Step 5: Scale matrix
            scale = hierarchy["scale"]
            kerning = typography["tracking"]
            line_index = 1 if hierarchy["position"] == "top" else 0  # 0=center, 1=top line

            scale_matrix = ScaleMatrix(
                scale=round(scale, 2),
                kerning=kerning,
                line_index=line_index,
            )

            # Step 6: Color palette
            color_palette = compute_color_palette(niche, is_accent_word)
            color_hex = color_palette["accent"] if is_accent_word else color_palette["primary"]
            bg_mat_swap_trigger = color_palette["bg_mat_swap_trigger"] and is_accent_word

            # Step 7: Blend mode
            is_impact_word = (scale == 1.0 and hierarchy["position"] == "center")
            blend_mode = determine_blend_mode(is_impact_word)

            # Step 8: Shadow and glow params
            # Drop Shadow: 10-15px distance, 20px blur, 40-60% opacity [4]
            shadow_distance = 12  # midpoint of 10-15px
            shadow_blur = 20      # fixed 20px
            shadow_opacity = 50   # midpoint of 40-60%
            glow_enabled = is_impact_word  # glow on impact words only

            shadow_and_glow_params = ShadowGlowParams(
                distance=shadow_distance,
                blur=shadow_blur,
                opacity=shadow_opacity,
                glow=glow_enabled,
            )

            # Step 9: SFX cue
            word_importance = "high_impact" if is_impact_word else "pop_in"
            is_phrase_transition = (word_idx == 0 and phrase_idx > 0)  # first word of subsequent phrases
            sfx = determine_sfx_cue(word_importance, is_phrase_transition)

            # Step 10: Build output
            output = AestheticCaptionOutput(
                phrase_text=phrase.get("text", word_text),
                font_family=typography["font_family"],
                font_weight=typography["font_weight"],
                scale_matrix=scale_matrix,
                color_hex=color_hex,
                bg_mat_swap_trigger=bg_mat_swap_trigger,
                blend_mode=blend_mode,
                shadow_and_glow_params=shadow_and_glow_params,
                sfx_cue=sfx,
            )

            results.append(output)

    return results

    # -------------------------------------------------------------------------
    # Convenience: to_dict batch conversion
    # -------------------------------------------------------------------------

    def to_dict_batch(outputs: List[AestheticCaptionOutput]) -> List[Dict[str, Any]]:
        """Convert list of AestheticCaptionOutput to list of dicts."""
        return [out.to_dict() for out in outputs]


# ---------------------------------------------------------------------------
# Convenience: also support already-parsed words format from Whisper/YouTube
# ---------------------------------------------------------------------------

def prepare_words_from_transcript(
    transcript_data: dict,
    niche_override: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Extract and format words from transcript data for the aesthetic engine.

    Accepts either:
    - faster-whisper result format
    - YouTube json3 format (via track.py parsers)
    - Simple list of {word, start, end} dicts

    Returns standardized word list for generate_aesthetic_captions().
    """
    words = []

    if not transcript_data:
        return words

    # Check format by looking at first key
    first_key = None
    for key in transcript_data:
        if key in ("words", "segm", "segments"):
            first_key = key
            break
        if isinstance(transcript_data[key], list) and len(transcript_data[key]) > 0:
            first_item = transcript_data[key][0]
            if isinstance(first_item, dict) and "word" in first_item:
                first_key = "whisper"
                break

    if first_key == "whisper":
        # faster-whisper format with "segments" key
        for segment in transcript_data.get("segments", []):
            for w in segment.get("words", []):
                word_text = w.get("word", "").strip()
                if word_text and word_text not in ("|", "[SIL]"):
                    words.append({
                        "word": word_text,
                        "start": float(w.get("start", 0)),
                        "end": float(w.get("end", 0)),
                    })
    elif first_key == "segments":
        # Alternative Whisper format - segments containing words
        for segment in transcript_data.get("segments", []):
            for w in segment.get("words", []):
                word_text = w.get("word", "").strip()
                if word_text and word_text not in ("|", "[SIL]"):
                    words.append({
                        "word": word_text,
                        "start": float(w.get("start", 0)),
                        "end": float(w.get("end", 0)),
                    })
    elif first_key == "events":
        # YouTube json3 format - would need parse_youtube_json3
        # For now, treat as basic list
        for key, val in transcript_data.items():
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict) and "word" in item:
                        words.append({
                            "word": item.get("word", str(item)),
                            "start": float(item.get("start", 0)),
                            "end": float(item.get("end", 0)),
                        })
    else:
        # Assume it's already a list of word dicts
        for item in transcript_data.get("words", []):
            if isinstance(item, dict) and "word" in item:
                words.append({
                    "word": item.get("word", ""),
                    "start": float(item.get("start", 0)),
                    "end": float(item.get("end", 0)),
                })

    # Apply niche override if provided
    if niche_override:
        # Could store for later use, but determine_niche will re-analyze
        pass

    # Sort by start time
    words.sort(key=lambda w: w.get("start", 0))

    return words


# ---------------------------------------------------------------------------
# Entry point for direct execution
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Quick smoke test
    sample_words = [
        {"word": "The", "start": 0.0, "end": 0.4},
        {"word": "rapid", "start": 0.4, "end": 0.8},
        {"word": "growth", "start": 0.8, "end": 1.3},
        {"word": "is", "start": 1.3, "end": 1.6},
        {"word": "explosive", "start": 1.6, "end": 2.1},
        {"word": "in", "start": 2.1, "end": 2.5},
        {"word": "finance", "start": 2.5, "end": 3.0},
        {"word": "markets", "start": 3.0, "end": 3.5},
    ]

    outputs = generate_aesthetic_captions(sample_words, style_name="vibrant_gold")

    print(f"Generated {len(outputs)} caption entries\n")
    for i, out in enumerate(outputs):
        d = out.to_dict()
        print(f"--- Entry {i+1} ---")
        for k, v in d.items():
            print(f"  {k}: {v}")
        print()

    # Also show JSON serialization
    import json
    print("\n=== Full JSON ===")
    print(json.dumps([out.to_dict() for out in outputs], indent=2, ensure_ascii=False))