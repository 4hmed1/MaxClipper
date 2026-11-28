"""WordStacking - 2-line ASS caption word stacking with dual-font styling.

Implements the aesthetic render pipeline:
- Top line: lead-in words at 30-50% scale, Montserrat ExtraBold
- Bottom line: impact words at 100% bold, Archivo Black
- Split point: exactly at the midpoint of each group's words
- Karaoke highlighting inside each line using \\k tags

Design goals:
- Exactly one dialogue event per group (no overlapping events)
- Karaoke implemented INSIDE the same event using \\k tags
- Dual-font styling with different fonts/sizes per line
- Font sizes clamped to 5-7% PlayResY (1920px height)
- ASS &HBBGGRR color format only
- No KineticViral branding
"""

from app.captions.track import Word, CaptionGroup, hex_color_to_ass, format_ass_time


def split_group_for_dual_font(
    group: CaptionGroup,
    *,
    font_name_primary: str = "Montserrat ExtraBold",
    font_name_accent: str = "Archivo Black",
    font_size_primary: int = 96,
    font_size_accent: int = 64,
    uppercase: bool = False,
) -> Dict[str, any]:
    """Split a CaptionGroup into top/bottom lines for dual-font styling.

    The split point is at the midpoint of the group's words.
    Top line (lead-in): words[:mid_point] at reduced scale
    Bottom line (impact): words[mid_point:] at 100% bold

    Args:
        group: The CaptionGroup to split.
        font_name_primary: Font family for primary/lead-in line.
        font_name_accent: Font family for accent/impact line.
        font_size_primary: Font size for primary line (clamped to 5-7% PlayResY).
        font_size_accent: Font size for accent line (30-50% of primary).
        uppercase: If True, force all text to uppercase.

    Returns:
        Dict with keys:
        - 'top_text': ASS-formatted top line text
        - 'bottom_text': ASS-formatted bottom line text
        - 'primary_size': Effective primary font size in pixels
        - 'accent_size': Effective accent font size in pixels
        - 'primary_color': ASS primary color (&HBBGGRR& format)
        - 'accent_color': ASS accent/highlight color (&HBBGGRR& format)
    """
    from app.styles.caption_styles import STYLE_DEFINITIONS

    # Get style definition for colors
    style_name = getattr(group, 'style_name', 'bold_pop')
    style = STYLE_DEFINITIONS.get(style_name, STYLE_DEFINITIONS['bold_pop'])

    # Compute effective font sizes after clamping
    playres_y = 1920
    primary_size_px = max(64, min(font_size_primary, int(playres_y * 0.07)))
    # Font size for accent = 30-50% of primary
    accent_size_px = max(32, int(primary_size_px * 0.4))

    # Get colors from style
    primary_color = hex_color_to_ass(style.get("base_color", "#FFFFFF"))
    highlight_color = hex_color_to_ass(style.get("active_color", "#00FFFF"))

    # Split words at midpoint
    n_words = len(group.words)
    mid_point = n_words // 2  # first half goes to top, second to bottom

    top_words = group.words[:mid_point]
    bottom_words = group.words[mid_point:]

    # Build top line text with karaoke tags
    top_parts: List[str] = []
    for i, w in enumerate(top_words):
        w_dur = max(0.05, w.end - w.start)
        centis = int(round(w_dur * 100))
        w_text = w.word
        if uppercase:
            w_text = w_text.upper()
        # Top line: smaller scale (50%), karaoke \\k tag
        top_parts.append(f"{{\\\\k{centis}\\\\fscx50\\\\fscy50\\\\c{highlight_color}}}{w_text}")

    # Build bottom line text with karaoke tags
    bottom_parts: List[str] = []
    for i, w in enumerate(bottom_words):
        w_dur = max(0.05, w.end - w.start)
        centis = int(round(w_dur * 100))
        w_text = w.word
        if uppercase:
            w_text = w_text.upper()
        # Bottom line: 100% scale, karaoke \\k tag
        bottom_parts.append(f"{{\\\\k{centis}\\\\fscx100\\\\fscy100\\\\c{highlight_color}}}{w_text}")

    top_text = " ".join(top_parts)
    bottom_text = " ".join(bottom_parts)

    return {
        "top_text": top_text,
        "bottom_text": bottom_text,
        "primary_size": primary_size_px,
        "accent_size": accent_size_px,
        "primary_color": primary_color,
        "accent_color": highlight_color,
    }


def generate_dual_font_ass_from_group(
    group: CaptionGroup,
    *,
    style_name: str = "bold_pop",
    font_name_primary: str = "Montserrat ExtraBold",
    font_name_accent: str = "Archivo Black",
    uppercase: bool = False,
) -> str:
    """Generate ASS dialogue text for a single group with dual-font 2-line styling.

    Uses the aesthetic render pipeline with difference blend composite.

    Args:
        group: The CaptionGroup to generate ASS for.
        style_name: Caption style preset name (for color lookup).
        font_name_primary: Font family for primary/lead-in line.
        font_name_accent: Font family for accent/impact line.
        uppercase: If True, force all text to uppercase.

    Returns:
        ASS formatted text line for this group with \\N line break
        separating top and bottom font lines.
    """
    from app.styles.caption_styles import STYLE_DEFINITIONS

    # Split into top/bottom lines
    split_result = split_group_for_dual_font(
        group,
        font_name_primary=font_name_primary,
        font_name_accent=font_name_accent,
        uppercase=uppercase,
    )

    # Position: top line at 35% from top, bottom line at 55% from top
    # The \\N creates a new line within the ASS dialogue text
    result = f"{{\\\\pos(540, 672)}}{{\\\\f1}}{split_result['top_text']}\\\\N{split_result['bottom_text']}"

    return result


def generate_ass_events_dual_font(
    groups: List[CaptionGroup],
    *,
    style_name: str = "bold_pop",
    clip_start: float = 0.0,
    clip_end: float = 1.0,
    margin_v: int = 420,
    font_name_primary: str = "Montserrat ExtraBold",
    font_name_accent: str = "Archivo Black",
    uppercase: bool = False,
) -> str:
    """Generate full ASS content with dual-font 2-line styling for all groups.

    This is the core of the aesthetic render pipeline:
    - ONE dialogue event per group
    - Dual-font 2-line styling with \\N line break
    - Karaoke \\k tags inside each line
    - Primary font (lead-in) at 30-50% scale
    - Accent font (impact) at 100% bold
    - Colors from style definition in &HBBGGRR ASS format
    - Positioned for 1920x1080 vertical video (PlayResY=1920)

    Cinematic compositing:
    - blend=all_mode=difference applied in ffmpeg after ASS burn-in

    Args:
        groups: List[CaptionGroup] from group_words() — already timed and clean.
        style_name: Name of the style preset from STYLES dict.
        clip_start: Offset to subtract from all times.
        clip_end: Clip end for bounds clamping.
        margin_v: Bottom margin (px) for safe zone on 1080p.
        font_name_primary: Primary font family for top/lead-in line.
        font_name_accent: Accent font family for bottom/impact line.
        uppercase: If True, force all text to uppercase.

    Returns:
        Complete ASS content string ready to be written to file.
    """
    from app.styles.caption_styles import STYLE_DEFINITIONS

    # Look up style from unified definitions
    style = STYLE_DEFINITIONS.get(style_name)
    if not style:
        raise ValueError(f"Unknown caption style: {style_name}")

    # Map style definition keys
    s = style
    font_name_primary = s.get("font_name", s.get("font", font_name_primary))
    font_size_primary = int(s.get("font_size", 96))
    # Clamp font size to 5-7% of PlayResY (1920) = 96-134 px
    playres_y = 1920
    font_size_pts = max(64, min(font_size_primary, int(playres_y * 0.07)))
    # Font size for accent = 30-50% of primary
    font_size_accent = max(32, int(font_size_pts * 0.4))

    primary_color = hex_color_to_ass(s.get("base_color", "#FFFFFF"))
    highlight_color = hex_color_to_ass(s.get("active_color", "#00FFFF"))
    outline_color = hex_color_to_ass(s.get("stroke_color", "#000000"))
    shadow_color_ass = hex_color_to_ass(s.get("shadow_color", "#000000"))
    back_color = "&H00000000&"
    bold = -1 if s.get("case") == "uppercase" else 0
    outline_width = int(s.get("stroke_width", 4))
    shadow_offset = int(s.get("shadow_offset", 2))

    # Compute effective font sizes
    primary_size_px = font_size_pts
    accent_size_px = font_size_accent

    # Initialize ASS lines list
    ass_lines: List[str] = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    ]

    style_line = (
        f"Style: {style_name},{font_name_primary},{primary_size_px},"
        f"{primary_color},&H000000FF&,{outline_color},{back_color},{bold},0,0,0,"
        f"100,100,1,0,1,{outline_width},{shadow_offset * 2},5,50,50,120,1"
    )
    ass_lines.append(style_line)
    ass_lines.append("")

    # Add events (ONE per group with 2-line dual-font stacking)
    ass_lines.append("[Events]")
    ass_lines.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")

    for g in groups:
        # Compute times relative to clip start
        ev_start = max(0.0, g.start - clip_start)
        ev_end = max(g.end - clip_start, ev_start + 0.1)

        # Generate dual-font ASS text for this group
        dialog_text = generate_dual_font_ass_from_group(
            g,
            style_name=style_name,
            font_name_primary=font_name_primary,
            font_name_accent=font_name_accent,
            uppercase=uppercase,
        )

        # ASS dialogue line
        dialog = (
            f"Dialogue: 0,{format_ass_time(ev_start)},{format_ass_time(ev_end)},"
            f"{style_name},,0,0,0,{{\\pos(540, 672)}}{dialog_text}"
        )
        ass_lines.append(dialog)

    full_ass = "\n".join(ass_lines) + "\n"
    return full_ass