"""NicheClassifier - Content theme classification for caption styling.

Classifies video content into niches (gaming, vlog, educational, etc.)
based on word patterns, hashtags, and metadata. Used to select
appropriate style presets automatically.

Design goals:
- Deterministic: same input always produces same niche
- Lightweight: no ML models, pure pattern matching
- Extensible: add new niche patterns without refactoring
"""

from typing import Dict, List, Optional, Tuple


# Niche patterns: keyword sets that identify content categories
_NICHE_PATTERNS: Dict[str, List[str]] = {
    "gaming": ["gaming", "play", "game", "playing", "win", "kill", "player", "victory"],
    "vlog": ["vlog", "daily", "day", "life", "walk", "talk", "story", "experience"],
    "educational": ["how", "learn", "tutorial", "teach", "know", "understand", "why"],
    "comedy": ["funny", "lol", "haha", "joke", "humor", "laugh", "roast"],
    "music": ["music", "song", "sing", "rap", "beat", "melody", "chorus"],
    "reaction": ["reaction", "omg", "wow", "no way", "really", "shocked"],
    "tech": ["tech", "gadget", "review", "spec", "feature", "performance"],
    "fitness": ["workout", "gym", "exercise", "fit", "strong", "training", "cardio"],
}


def classify_niche(
    words: List[str],
    *,
    hashtags: Optional[List[str]] = None,
    description: Optional[str] = None,
) -> str:
    """Classify the content niche based on word patterns.

    Args:
        words: List of word texts from the video/audio.
        hashtags: Optional list of hashtags from the video metadata.
        description: Optional description text.

    Returns:
        Niche category name (e.g., "gaming", "vlog", "educational").
        Always returns "general" if no pattern matches.
    """
    text = " ".join(words).lower()

    # Check hashtags
    if hashtags:
        for tag in hashtags:
            tag_lower = tag.lower().lstrip("#")
            text += " " + tag_lower

    # Check description
    if description:
        text += " " + description.lower()

    # Score each niche
    scores: Dict[str, int] = {}
    for niche, patterns in _NICHE_PATTERNS.items():
        score = sum(1 for p in patterns if p in text)
        if score > 0:
            scores[niche] = score

    # Return highest-scoring niche, or "general"
    if scores:
        return max(scores, key=scores.get)
    return "general"


def get_style_for_niche(
    niche: str,
    *,
    default_style: str = "bold_pop",
) -> str:
    """Map a niche to a recommended caption style.

    Args:
        niche: The content niche category.
        default_style: Fallback style if niche has no mapping.

    Returns:
        Recommended style name for the niche.
    """
    niche_style_map: Dict[str, str] = {
        "gaming": "bold_pop",
        "vlog": "editorial",
        "educational": "karaoke",
        "comedy": "bold_pop",
        "music": "karaoke",
        "reaction": "bold_pop",
        "tech": "editorial",
        "fitness": "bold_pop",
    }
    return niche_style_map.get(niche, default_style)