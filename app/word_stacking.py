#!/usr/bin/env python3
"""
Module 3: Line Hierarchy, Spatial Collision & Word Stacking Algorithm

Structures phrases into 2-4 word stacked micro-blocks with proper scale hierarchy
and face clearance (collision avoidance).
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import numpy as np

# Safe zone percentages of video height
SAFE_UPPER_PERCENT = 15    # Upper safe zone % from top
SAFE_LOWER_PERCENT = 85    # Lower safe zone % from top (bottom-third)
SAFE_MARGIN_PERCENT = 5    # Horizontal margin % from sides

# Scale hierarchy ratios
LEAD_IN_SCALE_RATIO = (0.3, 0.5)  # 30-50% of base size
IMPACT_SCALE_RATIO = 1.0          # 100% base size
GAP_BETWEEN_LINES_RATIO = 0.15    # 15% of font size gap between lines


@dataclass
class CaptionMicroBlock:
    """Represents a single micro-block (line) of caption text."""
    text: str
    scale_percent: float
    font: str
    weight: str
    color: str = "#FFFF00"
    x_pos: Optional[float] = None  # Normalized x position (0-1)
    y_pos: Optional[float] = None  # Normalized y position (0-1)


@dataclass
class WordStackingResult:
    """Result of word stacking algorithm."""
    line_1: Optional[CaptionMicroBlock]  # Lead-in phrase (top)
    line_2: Optional[CaptionMicroBlock]  # Impact word (bottom anchor)
    line_3: Optional[CaptionMicroBlock]  # Optional secondary
    line_4: Optional[CaptionMicroBlock]  # Optional tertiary
    face_clearance_y: float  # Y position where captions are anchored (normalized)


def detect_face_bottom_in_frame(
    video_frame_bgr: np.ndarray,
    face_cascade_path: str = "/usr/share/opencv/haarcascades/haarcascade_frontalface_alt.xml",
) -> Optional[float]:
    """
    Detect subject facial bounding box bottom in video frame.
    Returns y position as normalized percentage of frame height, or None if no face detected.
    """
    try:
        import cv2
        if video_frame_bgr is None or len(video_frame_bgr) == 0:
            return None
        face_cascade = cv2.CascadeClassifier(face_cascade_path)
        gray = cv2.cvtColor(video_frame_bgr, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
        
        if len(faces) > 0:
            # Use the largest face
            largest_face = max(faces, key=lambda f: f[2] * f[3])
            x, y, w, h = largest_face
            # Return normalized y position (bottom of face / frame height)
            # We don't have frame height here, return relative y
            return y / 480.0  # Approximate - in real use would use actual height
        return None
    except (ImportError, cv2.error):
        return None


def compute_word_stacking(
    words: List[Dict[str, Any]],
    video_frame_info: Optional[Dict[str, Any]] = None,
    niche: str = "default",
) -> WordStackingResult:
    """
    Structure phrases into 2-4 word stacked micro-blocks.

    Layout structure:
      [Lead-in Phrase (Small, Light Weight)]   <- Line 1 (Top)
            [IMPACT WORD (100% Scale, Heavy)]     <- Line 2 (Bottom Anchor)

    Rules:
    1. Lead-in/Context Words: Scale down to 30-50% of base font size,
       lighter weight, positioned on the top line
    2. Core Focus/Action Word: Scale to 100% base size, ultra-bold weight,
       positioned directly below the lead-in line
    3. Face clearance: Force captions into lower-third/mid-lower zones,
       ensuring text never overlaps speaker's face
    """
    result = WordStackingResult(
        line_1=None,
        line_2=None,
        line_3=None,
        line_4=None,
        face_clearance_y=0.6,  # Default: 60% down from top (lower third)
    )
    
    if not words:
        return result
    
    # Default face clearance - lower third of video
    # In production, this would be computed from actual face detection
    # For now, use fixed lower-third position at 65% video height
    result.face_clearance_y = 0.65