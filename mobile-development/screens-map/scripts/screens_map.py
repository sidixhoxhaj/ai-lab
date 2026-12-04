#!/usr/bin/env python3
"""Builds <output>/assets/screens.js from a capture tour's screenshots and manifests.

    screens_map.py --config screens-map.config.json [--root PROJECT_ROOT] [--init] [--update-template]

Reads, for each variant in the config, <shots>/<variant dir>/NN-name.png and that folder's manifest.jsonl (see
references/data-formats.md). Writes, under <output> (default "screens-map"):
  assets/screens.js                 window.SCREEN_MAP (generated, do not edit)
  assets/shots/<variant id>/<screen id>.png   the map's own copy of the shots, so it opens without the build folder
  views.json                        created empty if missing; hand-kept (screen id -> view name)
--init copies index.html and assets/map.js, map.css from the skill's templates when they are missing;
--update-template overwrites them. Python 3 standard library only.
"""
import argparse
import json
import re
import hashlib
import shutil
import struct
import sys
from datetime import date
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


def png_size(path: Path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def area_of(name: str, areas: list) -> str:
    """The area a screen belongs to: the first area with a prefix its name starts with, else the fallback."""
    for area in areas:
        for prefix in area.get("prefixes", []):
            if name.startswith(prefix):
                return area["name"]
    return next((a["name"] for a in areas if a.get("fallback")), "Other")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--update-template", action="store_true")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    cfg = json.loads(Path(args.config).read_text())
    out = root / cfg.get("output", "screens-map")
    assets = out / "assets"
    shots_in = root / cfg.get("shots", "build/screens")
    variants = cfg["variants"]
    areas = cfg.get("areas", [])
    if not any(a.get("fallback") for a in areas):
        areas = areas + [{"name": "Other", "prefixes": [], "fallback": True}]
    root_via = tuple(cfg.get("root_via_prefixes", ["tab."]))

    assets.mkdir(parents=True, exist_ok=True)
    if args.init or args.update_template:
        for src in [TEMPLATES / "index.html", *sorted((TEMPLATES / "assets").iterdir())]:
            dest = out / src.relative_to(TEMPLATES)
            if args.update_template or not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
    views_path = out / "views.json"
    if not views_path.exists():
        views_path.write_text("{}\n")

    screens: dict = {}
    order: list = []
    sizes = []
    for v in variants:
        folder = shots_in / v["dir"]
        if not folder.is_dir():
            print(f"variant {v['id']}: {folder} not found, skipped")
            continue
        for png in sorted(folder.glob("*.png")):
            name = re.sub(r"^\d+-", "", png.stem)
            if name.endswith("-scrolled"):
                continue
            if name not in screens:
                screens[name] = {"id": name, "group": area_of(name, areas), "from": None, "via": None, "shots": {}}
                order.append(name)
            screens[name]["shots"][v["id"]] = png
            if not sizes:
                sizes.append(png_size(png))
        manifest = folder / "manifest.jsonl"
        if manifest.exists():
            for line in manifest.read_text().splitlines():
                if not line.strip():
                    continue
                e = json.loads(line)
                s = screens.get(e.get("name"))
                # The first variant that knows a parent wins; the others usually agree.
                if s and s["from"] is None and e.get("from") in screens:
                    s["from"], s["via"] = e["from"], e.get("via")

    # A root control (a tab tap) starts a new branch at its area; a parent in another area is dropped, so every
    # lane starts with its own first screens.
    for s in screens.values():
        if (s["via"] or "").startswith(root_via) or (s["from"] and screens[s["from"]]["group"] != s["group"]):
            s["from"] = None

    views = json.loads(views_path.read_text())
    for name, view in views.items():
        if name in screens:
            screens[name]["view"] = view
        else:
            print(f"views.json: no screen called {name}")
    unlinked = [n for n in order if n not in views]
    if unlinked:
        print(f"{len(unlinked)} screens not in views.json: {', '.join(unlinked)}")

    shots_out = assets / "shots"
    if shots_out.exists():
        shutil.rmtree(shots_out)
    # Byte-identical screenshots (a placeholder, an unchanged splash) are stored once and shared.
    digest = {}
    for s in screens.values():
        for png in s["shots"].values():
            h = hashlib.sha256(Path(png).read_bytes()).hexdigest()
            digest[str(png)] = h
    uses = {}
    for h in digest.values():
        uses[h] = uses.get(h, 0) + 1
    copied = 0
    for s in screens.values():
        for vid, png in list(s["shots"].items()):
            h = digest[str(png)]
            dest = shots_out / "shared" / f"{h[:12]}.png" if uses[h] > 1 else shots_out / vid / f"{s['id']}.png"
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(png, dest)
                copied += 1
            s["shots"][vid] = dest.relative_to(out).as_posix()  # relative to index.html

    used = [a for a in areas if any(s["group"] == a["name"] for s in screens.values())]
    app = dict(cfg.get("app", {}))
    logo = app.get("logo")
    if logo and (root / logo).is_file():
        dest = assets / ("logo" + Path(logo).suffix)
        shutil.copy2(root / logo, dest)
        app["logo"] = dest.relative_to(out).as_posix()
    elif logo:
        print(f"logo {logo} not found")
        app.pop("logo")
    data = {
        "date": date.today().isoformat(),
        "app": app,
        "aspect": list(sizes[0]) if sizes and sizes[0] else None,
        "areas": [{k: a[k] for k in ("name", "color") if k in a} for a in used],
        "variants": [{k: v[k] for k in ("id", "group", "groupLabel", "mode", "label") if k in v} for v in variants],
        "screens": [screens[n] for n in order],
    }
    (assets / "screens.js").write_text("// Generated by scripts/screens_map.py. Do not edit.\nwindow.SCREEN_MAP = " + json.dumps(data, indent=1) + ";\n")
    print(f"{(assets / 'screens.js').relative_to(root)}: {len(order)} screens, {copied} screenshots copied")
    if not order:
        sys.exit("no screenshots found: check config shots and variants[].dir")


if __name__ == "__main__":
    main()
