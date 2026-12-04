#!/usr/bin/env python3
"""Generates the demo project's fake tour output (placeholder PNGs and manifests) under demo-app/build/screens.
Stdlib only. Run it once; then see README.md in this folder."""
import json, struct, zlib, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent / "demo-app"
W, H = 201, 437  # phone-shaped, small

def png(path, rows):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

def draw(name, dark, old):
    h = int(hashlib.md5(name.encode()).hexdigest()[:6], 16)
    accent = (60 + h % 150, 60 + (h >> 8) % 150, 60 + (h >> 16) % 150)
    bg = (24, 26, 30) if dark else (246, 247, 249)
    card = (44, 47, 54) if dark else (255, 255, 255)
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            c = bg
            if 20 <= y < 56 and 16 <= x < W - 16: c = accent                  # title bar
            elif 80 <= y < 80 + 3 * 90 and (y - 80) % 90 < 76 and 16 <= x < W - 16: c = card  # three cards
            elif old and y > H - 60 and 16 <= x < W - 16: c = accent         # the "old OS" has a bottom bar
            row += c
        rows.append(row)
    return rows

PLACEHOLDER = draw("placeholder", 0, 0)

# (name, parent, via, which variants lack it)
TOUR = [
    ("home", None, None), ("home-search", "home", "home.search"), ("home-profile", "home", "home.profile"),
    ("library", None, "tab.library"), ("library-item", "library", "library.row.0"), ("library-item-edit", "library-item", "item.edit"),
    ("settings", None, "tab.settings"), ("settings-theme", "settings", "settings.theme"), ("settings-about", "settings", "settings.about"),
]
MISSING = {("old-dark", "library-item-edit")}
for vid, d, dark, old in [("new-light", "new/light", 0, 0), ("new-dark", "new/dark", 1, 0), ("old-light", "old/light", 0, 1), ("old-dark", "old/dark", 1, 1)]:
    out = HERE / "build" / "screens" / d
    lines = []
    for n, (name, parent, via) in enumerate(TOUR, 1):
        if (vid, name) in MISSING: continue
        # One placeholder for every screen and variant: the builder stores it once, so the demo ships a single PNG.
        png(out / f"{n:02d}-{name}.png", PLACEHOLDER)
        e = {"n": f"{n:02d}", "name": name}
        if parent: e["from"] = parent
        if via: e["via"] = via
        lines.append(json.dumps(e, sort_keys=True))
    (out / "manifest.jsonl").write_text("\n".join(lines) + "\n")
print("demo tour written to", HERE / "build" / "screens")
