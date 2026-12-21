#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Split a green-screen sprite sheet into a transparent horizontal animation strip.

Pipeline: measure corner green -> chroma key + de-spill + soft alpha ->
connected components (one per frame, never equal-width slicing) ->
shared vertical band (keeps jump height) + horizontal centering ->
uniform scale to --height -> horizontal strip (RGBA PNG) + optional preview.

Usage:
  python split_sheet.py SHEET OUT.png [--frames N] [--height 110] [--pad 4]
                         [--preview PREV.png] [--json]

Exit codes:
  0 ok
  2 connected-component count does not match --frames (inspect the sheet / re-generate)
  3 invalid arguments or unreadable image

Examples:
  python split_sheet.py gem-actb-sheet.jpg actb-strip.png --frames 12 --height 108 --preview prev.png
  python split_sheet.py sheet.jpg strip.png                 # auto frame count, height 110
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image

try:
    import cv2
except Exception as exc:  # pragma: no cover
    print(json.dumps({"ok": False, "error": "opencv-python (cv2) is required: pip install opencv-python; " + str(exc)}), file=sys.stderr)
    sys.exit(3)

ALPHA_LO = 42.0        # distance below which a pixel is fully background
ALPHA_HI = 150.0       # distance above which a pixel is fully foreground
SPILL_DIV = 60.0       # green spill strength divisor
MIN_AREA_RATIO = 0.002 # ignore components smaller than this fraction of the sheet


def measure_key(rgb):
    """Estimate the green-screen color from the four corners of the sheet."""
    h, w = rgb.shape[:2]
    n = max(4, min(16, h // 4, w // 4))
    pts = np.concatenate([
        rgb[:n, :n].reshape(-1, 3), rgb[:n, -n:].reshape(-1, 3),
        rgb[-n:, :n].reshape(-1, 3), rgb[-n:, -n:].reshape(-1, 3),
    ])
    return np.median(pts, axis=0).astype(np.float32)


def key_frame(rgb, key):
    """Chroma key: return float RGB (de-spilled) and alpha in [0, 1]."""
    im = rgb.astype(np.float32)
    dist = np.sqrt(((im - key) ** 2).sum(axis=2))
    a = np.clip((dist - ALPHA_LO) / (ALPHA_HI - ALPHA_LO), 0.0, 1.0)
    a = a * a * (3.0 - 2.0 * a)
    aa = np.clip(a, 1e-3, 1.0)[..., None]
    fg = np.clip((im - (1.0 - aa) * key) / aa, 0.0, 255.0)
    g_excess = fg[..., 1] - np.maximum(fg[..., 0], fg[..., 2])
    spill = np.clip(g_excess / SPILL_DIV, 0.0, 1.0) * (a < 0.98)
    fg[..., 1] -= spill * g_excess
    return fg, a


def build_strip(sheet_path, out_path, frames, target_h, pad, preview_path):
    rgb = np.array(Image.open(sheet_path).convert("RGB"))
    key = measure_key(rgb)
    fg, alpha = key_frame(rgb, key)
    mask = (alpha > 0.16).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    comps = [i for i in range(1, n) if stats[i][4] > MIN_AREA_RATIO * mask.size]
    comps.sort(key=lambda i: stats[i][0])
    if frames is not None and len(comps) != frames:
        raise ValueError("connected components %d != expected frames %d; check separators or regenerate the sheet" % (len(comps), frames))
    if not comps:
        raise ValueError("no foreground component found; is the background really green?")
    frames = len(comps)
    xs = [int(stats[i][0]) for i in comps]
    ys = [int(stats[i][1]) for i in comps]
    ws = [int(stats[i][2]) for i in comps]
    hs = [int(stats[i][3]) for i in comps]
    y0 = max(0, min(ys) - pad)
    y1 = min(rgb.shape[0], max(y + h for y, h in zip(ys, hs)) + pad)
    cw = max(ws) + pad * 2
    band_h = y1 - y0
    scale = target_h / float(band_h)
    nw = max(1, int(round(cw * scale)))
    strip = Image.new("RGBA", (nw * frames, target_h), (0, 0, 0, 0))
    for k, ci in enumerate(comps):
        own = cv2.dilate((labels == ci).astype(np.uint8), np.ones((5, 5), np.uint8))
        a = alpha * own
        x_l = max(0, xs[k] - pad)
        x_r = min(rgb.shape[1], xs[k] + ws[k] + pad)
        rgba = np.dstack([np.clip(fg[y0:y1, x_l:x_r], 0, 255), np.clip(a[y0:y1, x_l:x_r] * 255.0, 0, 255)]).astype(np.uint8)
        canvas = np.zeros((band_h, cw, 4), np.uint8)
        ox = (cw - (x_r - x_l)) // 2
        canvas[:, ox:ox + (x_r - x_l)] = rgba
        strip.alpha_composite(Image.fromarray(canvas, "RGBA").resize((nw, target_h), Image.LANCZOS), (k * nw, 0))
    strip.save(out_path)
    if preview_path:
        bg = Image.new("RGBA", strip.size, (232, 238, 246, 255))
        bg.alpha_composite(strip)
        bg.convert("RGB").save(preview_path)
    return {
        "ok": True, "frames": frames, "cell": [nw, target_h], "band": [cw, band_h],
        "strip": list(strip.size), "key_rgb": [round(float(v), 1) for v in key],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sheet", help="input green-screen sprite sheet (jpg/png)")
    ap.add_argument("out", help="output transparent horizontal strip (png)")
    ap.add_argument("--frames", type=int, default=None, help="expected frame count (default: auto from components)")
    ap.add_argument("--height", type=int, default=110, help="output cell height in px (use 2-3x display height)")
    ap.add_argument("--pad", type=int, default=4, help="padding around each frame in band (px)")
    ap.add_argument("--preview", default=None, help="optional preview png on a light background")
    ap.add_argument("--json", action="store_true", help="print machine-readable JSON summary")
    args = ap.parse_args()
    if args.frames is not None and args.frames <= 0:
        ap.error("--frames must be > 0")
    try:
        res = build_strip(args.sheet, args.out, args.frames, args.height, args.pad, args.preview)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 2
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 3
    if args.json:
        print(json.dumps(res))
    else:
        print("ok frames=%d cell=%dx%d strip=%dx%d" % (res["frames"], res["cell"][0], res["cell"][1], res["strip"][0], res["strip"][1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
