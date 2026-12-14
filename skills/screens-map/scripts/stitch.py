#!/usr/bin/env python3
"""Stitches a screen's scroll pages into one full-length image.

    stitch.py OUT.png TOP.png PAGE1.png [PAGE2.png ...]

TOP is the screen as first shown; each PAGE is the same screen after one more scroll (see references/workflow.md,
"Scroll pages"). For each page the scroll distance is found by matching pixel rows with the page before; fixed bars
(navigation bar, tab bar, a floating button, the scroll indicator) are kept from the first and last page only. Needs
Pillow; screens_map.py calls stitch() when it can import it and stacks the pages in the map when it cannot. Returns
None, and writes nothing, when a page does not line up (a sheet that grew instead of scrolling, an animation), and
False when no page adds content below the first shot (a drag that only revealed a search field).
"""
import sys
from collections import Counter

from PIL import Image, ImageOps

EDGE = 0.04
GAP = 6
MIN_VOTES = 12


def rows(img):
    gray = img.convert("L")
    w, h = gray.size
    lo, hi = int(w * EDGE), int(w * (1 - EDGE))
    data = gray.tobytes()
    return [data[y * w + lo:y * w + hi] for y in range(h)]


def shift(prev, cur):
    seen = Counter(prev)
    where = {}
    for y, r in enumerate(prev):
        if seen[r] == 1:
            where[r] = y
    votes = Counter()
    for y, r in enumerate(cur):
        if r in where and where[r] != y:
            votes[where[r] - y] += 1
    if not votes:
        return None
    d, n = votes.most_common(1)[0]
    return d if n >= MIN_VOTES else None


def overlap_end(prev, cur, d):
    best = (-1, None)
    start = last = None
    gap = 0
    for y in range(max(0, -d), min(len(cur), len(prev) - d)):
        if cur[y] == prev[y + d]:
            if start is None:
                start = y
            last, gap = y, 0
        elif start is not None:
            gap += 1
            if gap > GAP:
                best = max(best, (last - start, last))
                start = None
    if start is not None:
        best = max(best, (last - start, last))
    return best[1]


def stitch(paths, out):
    imgs = [ImageOps.exif_transpose(Image.open(p)).convert("RGB") for p in paths]
    if len(imgs) < 2 or len({i.size for i in imgs}) != 1:
        return None
    w, h = imgs[0].size
    sig = [rows(i) for i in imgs]
    pieces = [[0, 0, h]]
    for k in range(1, len(imgs)):
        d = shift(sig[k - 1], sig[k])
        same = d is None and sum(a == b for a, b in zip(sig[k - 1], sig[k])) > 0.9 * h
        if same or (d is not None and d < 0):
            sig[k] = sig[k - 1]
            imgs[k] = imgs[k - 1]
            continue
        if d is None:
            return None
        c = overlap_end(sig[k - 1], sig[k], d)
        if c is None or c + d + 1 <= pieces[-1][1]:
            return None
        pieces[-1][2] = c + d + 1
        pieces.append([k, c + 1, h])
    if len(pieces) == 1:
        return False
    total = sum(b - a for _, a, b in pieces)
    canvas = Image.new("RGB", (w, total))
    y = 0
    for k, a, b in pieces:
        canvas.paste(imgs[k].crop((0, a, w, b)), (0, y))
        y += b - a
    canvas.save(out, optimize=True)
    return canvas.size


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    size = stitch(sys.argv[2:], sys.argv[1])
    print(size or ("no new content below the first shot" if size is False else "pages do not line up; nothing written"))
