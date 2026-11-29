#!/usr/bin/env python3
"""caption_clip.py - burn viral-style captions onto a clip. Local only, no API.

Usage:
  python caption_clip.py IN.mp4 OUT.mp4                       # editorial style, Whisper 'base'
  python caption_clip.py IN.mp4 OUT.mp4 --style bold --model small
  python caption_clip.py IN.mp4 OUT.mp4 --words words.json    # skip Whisper (json: [{"w":"hi","s":0.5,"e":0.8}])
Options: --fontsdir DIR  --niche creative|professional  --y 0.74  --no-snap  --no-flash  --keep-ass

It fails loudly (exit code 3) if the finished video does not contain visible caption pixels.
"""
import argparse, glob, json, os, re, statistics, subprocess, sys
import numpy as np

ACCENT, BRAND_B, WHITE, BLACK = "#E9C46A", "#C9524B", "#FFFFFF", "#000000"

STYLES = {
    "editorial": dict(max_words=3, stacked=True, impact_pct=0.072, lead_ratio=0.45, bord_pct=0.06,
                      tracking=-0.03, highlight=False, flash=True, upper=True),
    "bold": dict(max_words=3, stacked=False, impact_pct=0.075, lead_ratio=1.0, bord_pct=0.08,
                 tracking=0.0, highlight=True, flash=False, upper=True),
}
IMPACT_FONTS = ["Montserrat ExtraBold", "Inter ExtraBold", "Anton", "Archivo Black", "DejaVu Sans"]
LEAD_FONTS = ["Inter", "Montserrat", "Fira Sans", "DM Sans", "DejaVu Sans"]
SERIF_FONTS = ["Instrument Serif", "Playfair Display", "Crimson Text", "DejaVu Serif"]

POWER = set("never always free money rich million billion secret best worst love hate fear dream hope truth lie "
            "fast crazy insane huge massive biggest perfect real only zero nothing everything".split())
EMO = set("love hate dream hope fear pain heart believe trust truth life free never always home dead alive".split())
STOP = set("a an the and or but so to of in on at for with is are was were be been it this that i you he she we they "
           "my your our his her their me him them as if then than just very really like um uh yeah okay".split())


def hex_to_ass(h):
    h = h.lstrip("#")
    return "&H%s%s%s&" % (h[4:6].upper(), h[2:4].upper(), h[0:2].upper())


def ass_time(t):
    cs = int(round(max(0.0, t) * 100))
    h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return "%d:%02d:%02d.%02d" % (h, m, s, cs)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate", "-show_entries", "format=duration", "-of", "json", path]))
    st = j["streams"][0]
    n, d = st["r_frame_rate"].split("/")
    return int(st["width"]), int(st["height"]), float(n) / float(d or 1), float(j["format"]["duration"])


# ---------------------------------------------------------------- fonts
def available_fonts(fontsdir):
    fonts = {}

    def add(txt):
        for line in txt.splitlines():
            if "|" not in line:
                continue
            f, fam = line.split("|", 1)
            for p in fam.split(","):
                p = p.strip()
                if p:
                    fonts.setdefault(p.lower(), (p, f))
    if fontsdir:
        files = [f for f in glob.glob(os.path.join(fontsdir, "**", "*"), recursive=True)
                 if f.lower().endswith((".ttf", ".otf", ".ttc"))]
        if files:
            add(run(["fc-scan", "--format", "%{file}|%{family}\\n"] + files))
    add(run(["fc-list", "--format", "%{file}|%{family}\\n"]))
    return fonts


def pick_font(cands, fonts):
    for c in cands:
        if c.lower() in fonts:
            return fonts[c.lower()]
    return (cands[-1], None)


def text_width(font_file, size, text):
    try:
        from PIL import ImageFont
        return ImageFont.truetype(font_file, size).getlength(text)
    except Exception:
        return 0.6 * size * len(text)


# ---------------------------------------------------------------- words
def load_audio(path):
    """Decode with ffmpeg to 16 kHz mono float32 (also avoids PyAV decode bugs inside faster-whisper)."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


_MODELS = {}


def transcribe(audio, model_name):
    from faster_whisper import WhisperModel
    if model_name not in _MODELS:
        _MODELS[model_name] = WhisperModel(model_name, device="cpu", compute_type="int8")
    model = _MODELS[model_name]
    segs, info = model.transcribe(audio, word_timestamps=True, vad_filter=True)
    words = []
    for s in segs:
        for w in (s.words or []):
            words.append({"w": w.word, "s": float(w.start), "e": float(w.end)})
    print("transcribed %d words (language=%s)" % (len(words), info.language))
    return words


def clean_words(words):
    out, prev_s = [], 0.0
    for w in words:
        t = re.sub(r"\s+", " ", str(w["w"])).strip()
        if not t or re.fullmatch(r"[\u266a\u266b\u266c\[\]\(\)\s*.\-]+", t) or re.fullmatch(r"\[.*\]", t):
            continue
        s = max(float(w["s"]), prev_s)
        e = max(float(w["e"]), s + 0.08)
        out.append({"w": t, "s": s, "e": e})
        prev_s = s
    return out


def snap_onsets(words, a, win=0.12):
    hop = 160
    n = len(a) // hop
    if n < 10:
        return 0.0
    rms = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
    d = np.diff(20 * np.log10(rms + 1e-6), prepend=0.0)
    shifts, w_frames, prev = [], int(win / 0.01), 0.0
    for w in words:
        c = int(w["s"] / 0.01)
        lo, hi = max(1, c - w_frames), min(n - 1, c + w_frames)
        if hi > lo:
            seg = d[lo:hi + 1]
            if seg.max() > 6.0:
                new = (lo + int(seg.argmax())) * 0.01
                new = min(max(new, prev), w["e"] - 0.04)
                shifts.append(new - w["s"])
                w["s"] = new
        prev = w["s"]
    return statistics.median(shifts) if shifts else 0.0


def word_score(w, is_last):
    t = re.sub(r"[^\w%$]", "", w["w"].lower())
    s = 0.0
    if re.search(r"\d", t) or "%" in t or "$" in t:
        s += 5
    if t in POWER:
        s += 4
    if t in EMO:
        s += 3
    if t in STOP:
        s -= 3
    return s + min(len(t), 9) * 0.3 + (w["e"] - w["s"]) * 2 + (0.5 if is_last else 0)


def make_groups(words, max_words):
    groups, cur = [], []
    for w in words:
        if cur:
            gap = w["s"] - cur[-1]["e"]
            if gap > 0.25 or len(cur) >= max_words or re.search(r"[.?!,;:]$", cur[-1]["w"]) or w["e"] - cur[0]["s"] > 1.7:
                groups.append(cur)
                cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    # never end a group on a filler word: carry it to the next group
    for i in range(len(groups) - 1):
        g = groups[i]
        last = re.sub(r"[^\w]", "", g[-1]["w"].lower())
        if len(g) >= 2 and last in STOP and not re.search(r"[.?!,;:]$", g[-1]["w"]):
            groups[i + 1].insert(0, g.pop())
    out = []
    for i, g in enumerate(groups):
        start = g[0]["s"] - 0.03
        end = g[-1]["e"] + 0.12
        end = max(end, start + 0.35)
        if i + 1 < len(groups):
            end = min(end, groups[i + 1][0]["s"] - 0.03 - 0.01) if groups[i + 1][0]["s"] - 0.04 > start + 0.25 else end
        out.append({"words": g, "start": max(0.0, start), "end": end})
    return out


# ---------------------------------------------------------------- ASS
def clean_display(t, upper):
    t = re.sub(r"[,;:.]+$", "", t).replace("{", "").replace("}", "").replace("\\", "")
    return t.upper() if upper else t


def build_ass(groups, W, H, fps, style_name, niche, fonts, y_frac, use_flash):
    S = STYLES[style_name]
    impact = int(round(S["impact_pct"] * H))
    lead = max(18, int(round(impact * S["lead_ratio"])))
    bord = max(2, int(round(impact * S["bord_pct"])))
    lbord = max(2, int(round(lead * 0.07))) if S["stacked"] else bord
    fam_i, file_i = pick_font(IMPACT_FONTS, fonts)
    fam_l, file_l = pick_font(LEAD_FONTS, fonts)
    fam_s, file_s = pick_font(SERIF_FONTS, fonts)
    heavy = lambda fam: 0 if re.search(r"extra|black|anton|heavy", fam.lower()) else -1
    track = int(round(S["tracking"] * impact))
    x, y = W // 2, int(y_frac * H)
    sh = max(3, int(round(H * 0.0055)))
    ev, last_serif, last_flash = [], -99, -99

    def seg(text, a, fam, size, color, bd, bold, ital, spacing, mode, pop=False, a_target=0, hidden=False):
        tags = "\\fn%s\\fs%d\\b%d\\i%d\\fsp%d\\1c%s\\3c%s\\bord%d\\fscx100\\fscy100" % (
            fam, size, bold, ital, spacing, color, BLACK_A if mode == "main" else color, bd)
        if mode == "shadow":
            tags = tags.replace("\\3c%s" % color, "\\3c%s" % BLACK_A)
        if hidden:
            tags += "\\alpha&HFF&"
        elif mode == "flash":
            tags += "\\alpha&H00&"
        elif pop:
            tags += ("\\alpha&HFF&\\fscx70\\fscy70\\t(%d,%d,\\alpha&H%02X&\\fscx108\\fscy108)\\t(%d,%d,\\fscx100\\fscy100)"
                     % (a, a + 80, a_target, a + 80, a + 140))
        else:
            tags += "\\alpha&HFF&\\t(%d,%d,\\alpha&H%02X&)" % (a, a + 50, a_target)
        return "{%s}%s" % (tags, text)

    BLACK_A = hex_to_ass(BLACK)
    for gi, g in enumerate(groups):
        ws, g0 = g["words"], g["start"]
        stacked = S["stacked"] and len(ws) >= 2
        imp = ws[-1]
        sc = word_score(imp, True)
        t_imp = re.sub(r"[^\w]", "", imp["w"].lower())
        use_serif = (niche == "creative" and S["stacked"] and t_imp in EMO and gi - last_serif > 4)
        if use_serif:
            last_serif = gi
        key = use_flash and S["flash"] and sc >= 4 and gi - last_flash > 4
        if key:
            last_flash = gi
        rel = lambda w: int(round((w["s"] - g0) * 1000))
        # auto-fit: shrink this group's text so every line stays inside 86% of the frame width
        imp_txt = clean_display(imp["w"], S["upper"] and not use_serif)
        fit = 1.0
        try:
            if stacked:
                lead_txt = " ".join(clean_display(w["w"], False) for w in ws[:-1])
                wide = max(text_width(file_l, lead, lead_txt),
                           text_width(file_s if use_serif else file_i, impact, imp_txt) + abs(track) * len(imp_txt), 1)
            else:
                line = " ".join(clean_display(w["w"], S["upper"]) for w in ws)
                wide = max(text_width(file_i, impact, line) + abs(track) * len(line), 1)
            fit = min(1.0, 0.86 * W / wide)
        except Exception:
            fit = 1.0
        imp_g, lead_g = max(16, int(impact * fit)), max(14, int(lead * fit))
        bord_g, lbord_g = max(2, int(bord * fit)), max(2, int(lbord * fit))
        track_g = int(round(S["tracking"] * imp_g))

        def block(mode):
            parts, a_t = [], {"main": 0, "shadow": 0x80, "glow": 0xB4, "flash": 0}[mode]
            col_main = hex_to_ass(WHITE)
            col_acc = hex_to_ass(ACCENT)
            col_for = {"main": col_main, "shadow": BLACK_A, "glow": col_acc, "flash": hex_to_ass(BRAND_B)}[mode]
            if stacked:
                for i, w in enumerate(ws[:-1]):
                    txt = (" " if i else "") + clean_display(w["w"], False)
                    parts.append(seg(txt, rel(w), fam_l, lead_g, col_for, lbord_g, -1 if mode != "shadow" else -1, 0, 0, mode,
                                     a_target=a_t, hidden=mode in ("glow", "flash")))
                parts.append("\\N")
            for i, w in enumerate(ws):
                is_imp = (i == len(ws) - 1)
                if stacked and not is_imp:
                    continue
                txt = clean_display(w["w"], S["upper"] and not use_serif) if (is_imp or not stacked) else ""
                if not stacked and i:
                    txt = " " + txt
                fam = fam_s if (use_serif and is_imp) else (fam_i if True else fam_l)
                size = int(imp_g * 1.15) if (use_serif and is_imp) else imp_g
                color = col_for
                if mode == "main" and is_imp and S["stacked"]:
                    color = col_acc
                bd = bord_g * 2 if mode == "glow" else bord_g
                p = seg(txt, rel(w), fam, size, color, bd, 0 if use_serif else heavy(fam), 1 if use_serif else 0,
                        0 if use_serif else track_g, mode, pop=(is_imp and S["stacked"]), a_target=a_t,
                        hidden=(mode in ("glow", "flash") and not (is_imp and S["stacked"])))
                if S["highlight"] and mode == "main":
                    a0, a1 = rel(w), int(round((w["e"] - g0) * 1000))
                    p = p.replace("}", "\\t(%d,%d,\\1c%s)\\t(%d,%d,\\1c%s)}" % (a0, a0, col_acc, a1, a1, col_main), 1)
                parts.append(p)
            return "".join(parts)

        pos = "\\an5\\pos(%d,%d)" % (x, y)
        fade = "\\fad(0,60)"
        grp_pop = "" if stacked else "\\fscx85\\fscy85\\t(0,120,\\fscx100\\fscy100)"
        st, en = ass_time(g["start"]), ass_time(g["end"])
        ev.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,{\\an5\\pos(%d,%d)\\blur%d%s}%s" % (st, en, x + sh, y + sh + 2, max(6, sh + 4), fade, block("shadow")))
        if S["stacked"]:
            ev.append("Dialogue: 1,%s,%s,Cap,,0,0,0,,{%s\\blur%d%s}%s" % (st, en, pos, max(10, imp_g // 6), fade, block("glow")))
        ev.append("Dialogue: 3,%s,%s,Cap,,0,0,0,,{%s%s%s}%s" % (st, en, pos, grp_pop, fade, block("main")))
        if key and S["stacked"]:
            t0 = g0 + rel(imp) / 1000.0 + 0.10
            t1 = t0 + 2.0 / max(fps, 20.0)
            word = clean_display(imp["w"], S["upper"])
            wpx = text_width(file_s if use_serif else file_i, imp_g, word) + abs(track_g) * len(word) + imp_g * 0.36
            hpx = imp_g * 1.05
            cy = y + ((lead_g * 1.2) / 2.0 if stacked else 0)
            x0, y0 = int(x - wpx / 2), int(cy - hpx / 2)
            box = "{\\an7\\pos(%d,%d)\\p1\\bord0\\shad0\\1c%s}m 0 0 l %d 0 l %d %d l 0 %d{\\p0}" % (
                x0, y0, hex_to_ass(ACCENT), wpx, wpx, hpx, hpx)
            ev.append("Dialogue: 4,%s,%s,Cap,,0,0,0,,%s" % (ass_time(t0), ass_time(t1), box))
            ev.append("Dialogue: 5,%s,%s,Cap,,0,0,0,,{%s}%s" % (ass_time(t0), ass_time(t1), pos, block("flash").replace("\\alpha&HFF&\\t", "\\alpha&H00&\\t")))

    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nScaledBorderAndShadow: yes\nWrapStyle: 2\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
            "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\nStyle: Cap,%s,%d,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,%d,0,5,40,40,40,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n") % (W, H, fam_i, impact, bord)
    info = {"impact_font": fam_i, "lead_font": fam_l, "serif_font": fam_s, "impact_px": impact, "lead_px": lead}
    return head + "\n".join(ev) + "\n", info


# ---------------------------------------------------------------- burn + proof
def burn(inp, out, ass, fontsdir):
    esc = lambda p: p.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    flt = "ass='%s'" % esc(os.path.abspath(ass))
    if fontsdir:
        flt += ":fontsdir='%s'" % esc(os.path.abspath(fontsdir))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", inp, "-vf", flt, "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg burn failed: " + r.stderr[-800:])


def frame_rgb(path, t, W, H):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "%.3f" % t, "-i", path, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(raw) < W * H * 3:
        return None
    return np.frombuffer(raw[:W * H * 3], dtype=np.uint8).reshape(H, W, 3).astype(int)


def verify(inp, out, groups, W, H, y_frac):
    y0, y1 = int(max(0, (y_frac - 0.14) * H)), int(min(H, (y_frac + 0.14) * H))
    res = []
    for g in groups:
        if g["end"] - g["start"] < 0.5:
            continue
        t = g["start"] + 0.40
        a, b = frame_rgb(inp, t, W, H), frame_rgb(out, t, W, H)
        if a is None or b is None:
            continue
        res.append(float((np.abs(a[y0:y1] - b[y0:y1]).max(axis=2) > 60).mean() * 100))
        if len(res) >= 4:
            break
    return res


def caption_video(inp, out, style="editorial", niche="creative", model="base", fontsdir=None, words=None,
                  y=0.74, snap=True, flash=True, keep_ass=False):
    """Caption one video. Returns (ok, message). Never raises. `words` = list of {"w","s","e"} or None (Whisper)."""
    try:
        if fontsdir is None:
            for cand in ("app/assets/fonts", "assets/fonts"):
                if os.path.isdir(cand):
                    fontsdir = cand
                    break
        W, H, fps, dur = probe(inp)
        given = words is not None
        audio = None if (given and not snap) else load_audio(inp)
        if audio is not None and len(audio) < 1600:
            return False, "could not decode audio from the input"
        ws = clean_words(words if given else transcribe(audio, model))
        if not ws:
            return False, "no words found (silent video?)"
        note = ""
        if snap and not given:
            note = "onset shift %+.0f ms" % (snap_onsets(ws, audio) * 1000)
        groups = make_groups(ws, STYLES[style]["max_words"])
        fonts = available_fonts(fontsdir)
        ass, info = build_ass(groups, W, H, fps, style, niche, fonts, y, flash)
        ass_path = os.path.splitext(out)[0] + ".ass"
        open(ass_path, "w", encoding="utf-8").write(ass)
        burn(inp, out, ass_path, fontsdir)
        res = verify(inp, out, groups, W, H, y)
        if not keep_ass:
            try:
                os.remove(ass_path)
            except OSError:
                pass
        if not res or max(res) < 0.3:
            return False, "captions are NOT visible in the output (pixel check %s)" % res
        return True, "OK: %d words, %d groups, fonts %s / %s, pixel check max %.2f%% %s" % (
            len(ws), len(groups), info["impact_font"], info["lead_font"], max(res), note)
    except Exception as e:
        return False, "%s: %s" % (type(e).__name__, e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--style", default="editorial", choices=list(STYLES))
    ap.add_argument("--model", default="base")
    ap.add_argument("--fontsdir", default=None)
    ap.add_argument("--niche", default="creative", choices=["creative", "professional"])
    ap.add_argument("--words", default=None)
    ap.add_argument("--y", type=float, default=0.74)
    ap.add_argument("--no-snap", action="store_true"); ap.add_argument("--no-flash", action="store_true")
    ap.add_argument("--keep-ass", action="store_true")
    a = ap.parse_args()
    words = json.load(open(a.words)) if a.words else None
    ok, msg = caption_video(a.inp, a.out, a.style, a.niche, a.model, a.fontsdir, words, a.y,
                            not a.no_snap, not a.no_flash, a.keep_ass)
    print(msg)
    sys.exit(0 if ok else 3)


if __name__ == "__main__":
    main()
