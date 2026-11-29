#!/usr/bin/env python3
"""IMMUTABLE acceptance check. Usage: pixel_diff.py WITH_CAPTIONS.mp4 WITHOUT_CAPTIONS.mp4 [--y 0.74]
PASS only if caption pixels (difference between the two videos inside the caption zone) are visible
in at least 3 of 16 evenly spaced samples. Both videos must have the same size."""
import json, subprocess, sys
import numpy as np

def info(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height", "-show_entries", "format=duration", "-of", "json", p], capture_output=True, text=True).stdout)
    return int(j["streams"][0]["width"]), int(j["streams"][0]["height"]), float(j["format"]["duration"])

def frame(p, t, W, H):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "%.3f" % t, "-i", p, "-frames:v", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return None if len(raw) < W * H * 3 else np.frombuffer(raw[:W * H * 3], dtype=np.uint8).reshape(H, W, 3).astype(int)

def main():
    a = sys.argv[1:]
    if len(a) < 2: print("usage: pixel_diff.py WITH.mp4 WITHOUT.mp4 [--y 0.74]"); sys.exit(2)
    y = float(a[a.index("--y") + 1]) if "--y" in a else 0.74
    W, H, D = info(a[0]); W2, H2, _ = info(a[1])
    if (W, H) != (W2, H2): print("FAIL: sizes differ", (W, H), (W2, H2)); sys.exit(1)
    y0, y1 = int(max(0, (y - 0.16) * H)), int(min(H, (y + 0.16) * H))
    hits, rows = 0, []
    for i in range(16):
        t = D * (i + 0.5) / 16
        f1, f2 = frame(a[0], t, W, H), frame(a[1], t, W, H)
        if f1 is None or f2 is None: continue
        pct = float((np.abs(f1[y0:y1] - f2[y0:y1]).max(axis=2) > 60).mean() * 100)
        rows.append("%.1fs:%.2f%%" % (t, pct)); hits += pct >= 0.3
    print("samples:", " ".join(rows))
    print("RESULT:", "PASS" if hits >= 3 else "FAIL", "(caption pixels visible in %d of 16 samples, need >= 3)" % hits)
    sys.exit(0 if hits >= 3 else 1)
main()
