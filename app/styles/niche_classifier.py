#!/usr/bin/env python3
"""
Module 2: Niche Typographic Classifier & Font Engine

Automated niche rule engine to assign typography based on video content classification.
"""

from typing import Literal, Dict, Any, Optional
from enum import Enum


class NicheType(Enum):
    """Supported video content niches."""
    PROFESSIONAL = "professional"    # Finance, Edu, Corporate
    CREATIVE = "creative"            # Vlog, Art, Lifestyle
    DEFAULT = "default"              # Generic fallback


class FontFamily(Enum):
    """Supported font families."""
    HELVETICA_NEUE = "Helvetica Neue"
    INTER = "Inter"
    MONTEREST = "Montserrat"
    INSTRUMENTAL_SERIF = "Instrumental Serif"
    ANTON = "Anton"


class TrackingKerning(Enum):
    """Tracking/kerning values."""
    TIGHT_MINUS_40 = -40
    TIGHT_MINUS_30 = -30
    TIGHT_MINUS_20 = -20
    NORMAL = 0


def classify_niche(
    video_metadata: Dict[str, Any],
    transcript_text: str = "",
) -> NicheType:
    """
    Classify the video niche based on metadata and transcript content.
    
    Rules:
    - Professional/Finance/Educational keywords → NicheType.PROFESSIONAL
    - Creative/Vlog/Artistic keywords → NicheType.CREATIVE
    - Default fallback → NicheType.DEFAULT
    """
    text = (transcript_text + " " + str(video_metadata)).lower()
    
    professional_keywords = {
        "finance", "invest", "market", "stock", "economy", "business",
        "education", "learn", "tutorial", "financial", "accounting",
        "crypto", "trading", "analysis", "portfolio"
    }
    
    creative_keywords = {
        "art", "design", "creative", "vlog", "lifestyle", "travel",
        "photography", "aesthetic", "fashion", "style", "painting",
        "gallery", "exhibit", "inspiration"
    }
    
    prof_score = sum(1 for kw in professional_keywords if kw in text)
    cre_score = sum(1 for kw in creative_keywords if kw in text)
    
    if prof_score > cre_score and prof_score > 0:
        return NicheType.PROFESSIONAL
    elif cre_score > prof_score and cre_score > 0:
        return NicheType.CREATIVE
    else:
        return NicheType.DEFAULT


def get_typography_config(
    niche: NicheType,
    primary_color: str = "#FFFF00",
    accent_color: str = "#FF0000",
) -> Dict[str, Any]:
    """
    Get typography configuration based on niche type.
    
    Returns dict with:
    - primary_font: Font family name
    - primary_font_weight: Font weight
    - accent_font: Accent font (for creative niche)
    - primary_color: Main text color
    - accent_color: Accent/impact word color
    - tracking_kerning: Letter spacing value
    - blend_mode: ASS compositing mode
    """
    config: Dict[str, Any] = {
        "primary_color": primary_color,
        "accent_color": accent_color,
        "blend_mode": "difference",  # Default cinematic mode
    }
    
    if niche == NicheType.PROFESSIONAL:
        config.update({
            "primary_font": FontFamily.HELVETICA_NEUE.value,
            "primary_font_weight": "Bold",
            "accent_font": None,  # No accent font for professional
            "tracking_kerning": TrackingKerning.TIGHT_MINUS_30.value,
            "blend_mode": "difference",
        })
    elif niche == NicheType.CREATIVE:
        config.update({
            "primary_font": FontFamily.MONTEREST.value,
            "primary_font_weight": "Bold",
            "accent_font": FontFamily.INSTRUMENTAL_SERIF.value,
            "tracking_kerning": TrackingKerning.TIGHT_MINUS_20.value,
            "blend_mode": "difference",
        })
    else:  # DEFAULT
        config.update({
            "primary_font": FontFamily.INTER.value,
            "primary_font_weight": "Bold",
            "accent_font": None,
            "tracking_kerning": TrackingKerning.TIGHT_MINUS_20.value,
            "blend_mode": "difference",
        })
    
    return config


def apply_professional_kerning(
    text: str,
    tracking: int = TrackingKerning.TIGHT_MINUS_30.value,
) -> str:
    """
    Apply negative letter spacing to squish characters tightly together
    for a dense, high-budget graphic look (professional niche).
    """
    # In ASS, we use the Spacing field in the style line
    # Negative tracking means characters are compressed
    if tracking < 0:
        # Return text with ASS spacing tag applied later via style
        return text
    return text


def apply_creative_dual_font_system(
    words: List[Dict[str, Any]],
    is_impact_word: bool = False,
) -> Dict[str, str]:
    """
    Apply dual-font system for creative niche:
    - Primary Font: Heavy Sans-Serif for ~90% of words
    - Accent Font: High-contrast luxury Serif Italic for impact words
    
    Returns dict mapping word index to font selection.
    """
    font_map: Dict[str, str] = {}
    
    for i, word in enumerate(words):
        # In a real implementation, we'd detect impact words based on
        # semantic importance, position in phrase, or user marking
        # For now, mark every 7th word + specific emotional anchors
        if is_impact_word or (i % 7 == 0 and len(words) > 7):
            font_map[i] = "accent"  # Instrumental Serif Italic
        else:
            font_map[i] = "primary"  # Montserrat ExtraBold
    
    return font_map