#!/usr/bin/env python3
"""Immutable ASS linter. Usage: ass_lint.py FILE.ass [--fontsdir DIR] [--min-events N]"""
import re, subprocess, sys, glob

def families(fontsdir):
    fams = set()
    def add(out):
        for line in out.splitlines():
            for p in line.split(","):
                if p.strip():
                    fams.add(p.strip().lower())
    try:
        add(subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout)
    except Exception:
        pass
    if fontsdir:
        for f in glob.glob(fontsdir.rstrip("/") + "/**/*", recursive=True):
            if f.lower().endswith((".ttf", ".otf", ".ttc")):
                try:
                    add(subprocess.run(["fc-scan", "--format", "%{family}\\n", f],
                                       capture_output=True, text=True).stdout)
                except Exception:
                    pass
    return fams

def main():
    args = sys.argv[1:]
    if not args:
        print("usage: ass_lint.py FILE.ass [--fontsdir DIR] [--min-events N]"); sys.exit(2)
    path = args[0]; fontsdir = None; min_events = 3
    if "--fontsdir" in args: fontsdir = args[args.index("--fontsdir") + 1]
    if "--min-events" in args: min_events = int(args[args.index("--min-events") + 1])
    t = open(path, encoding="utf-8", errors="replace").read()
    errs, warns = [], []
    m = re.search(r"^PlayResY:\s*(\d+)", t, re.M)
    resy = int(m.group(1)) if m else 0
    if resy <= 0: errs.append("PlayResY missing")
    if re.search(r"#[0-9A-Fa-f]{6}", t): errs.append("contains #RRGGBB colors (invalid in ASS)")
    fams = families(fontsdir)
    styles = {}
    for s in re.findall(r"^Style:\s*(.+)$", t, re.M):
        f = [x.strip() for x in s.split(",")]
        if len(f) < 7: errs.append("bad Style line: " + s[:60]); continue
        styles[f[0]] = f
        if fams and f[1].lower() not in fams:
            errs.append("font family %r not found (libass will silently fall back)" % f[1])
        try:
            size = float(f[2])
            if resy and size > 0.09 * resy: errs.append("font size %s > 9%% of PlayResY in style %s" % (f[2], f[0]))
        except ValueError:
            errs.append("non-numeric font size in style " + f[0])
        for c in f[3:7]:
            if not re.fullmatch(r"&H[0-9A-Fa-f]{6,8}&?", c): errs.append("invalid color %r in style %s" % (c, f[0]))
    if not styles: errs.append("no Style lines")
    ev = re.findall(r"^Dialogue:\s*(\d+),([^,]+),([^,]+),([^,]*),([^,]*),[^,]*,[^,]*,[^,]*,[^,]*,(.*)$", t, re.M)
    if len(ev) < min_events: errs.append("only %d Dialogue events (min %d)" % (len(ev), min_events))
    def secs(x):
        h, mi, s = x.split(":"); return int(h) * 3600 + int(mi) * 60 + float(s)
    short = 0
    for layer, st, en, style, name, text in ev:
        if style not in styles: errs.append("Dialogue uses unknown style %r" % style); break
        if secs(en) <= secs(st): errs.append("event with end <= start at " + st); break
        if secs(en) - secs(st) < 0.25: short += 1
        for v in re.findall(r"\\(?:[1-4]c|c)(?!lip)([^\\}]*)", text):
            if v and not re.fullmatch(r"&H[0-9A-Fa-f]{6,8}&?", v):
                errs.append("invalid inline color %r" % v); break
    if ev and short / len(ev) > 0.25: errs.append("%d of %d events shorter than 250 ms" % (short, len(ev)))
    print("ASS LINT:", path)
    for w in warns: print("  WARN:", w)
    for e in errs: print("  FAIL:", e)
    print("  events=%d styles=%d" % (len(ev), len(styles)))
    print("RESULT:", "FAIL" if errs else "PASS")
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()