#!/usr/bin/env python3
"""Builds <output>/assets/screens.js from a capture tour's screenshots and manifests.

    screens_map.py --config screens-map.config.json [--root PROJECT_ROOT] [--init] [--update-template]

Reads, for each variant in the config, <shots>/<variant dir>/NN-name.png and that folder's manifest.jsonl (see
references/data-formats.md). Writes, under <output> (default "screens-map"):
  assets/screens.js                 window.SCREEN_MAP (generated, do not edit)
  assets/shots/<variant id>/<screen id>.png   the map's own copy of the shots, so it opens without the build folder
  views.json                        created empty if missing; hand-kept (screen id -> view name)
--init copies index.html and assets/map.js, map.css from the skill's templates when they are missing;
--update-template overwrites them. Python 3 standard library only; with Pillow installed, scroll pages are stitched
into full-length shots (scripts/stitch.py), without it they are shown as stacked pages.
"""
import argparse
import json
import os
import re
import hashlib
import shutil
import struct
import sys
from datetime import date
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


# The page's colours. A neutral default; the config's "theme" block overrides any token for light and/or dark, and
# whatever it leaves out is derived from its accent (soft tints, focus, area colours) or kept from the default.
DEFAULT_THEME = {
    "light": {"accent": "#3366ff", "bg": "#f4f5f7", "lane": "#ffffff", "card": "#ffffff", "ink": "#15171a", "muted": "#5f6670",
              "line": "#b8bec7", "rule": "#e2e5ea", "edge": "#c4c9d1", "dots": "#dde1e6", "alert": "#e5322d", "unlinked": "#8a9099"},
    "dark":  {"accent": "#7fa4ff", "bg": "#0f1114", "lane": "#16191d", "card": "#1b1e23", "ink": "#eef0f3", "muted": "#9aa1ab",
              "line": "#474e57", "rule": "#262a30", "edge": "#4a515a", "dots": "#22262b", "alert": "#ff5a52", "unlinked": "#7d848d"},
}
TIERS = {
    "light": [("#d9f3ec", "#0b5a47"), ("#dbe8ff", "#1b3f95"), ("#ffe6c7", "#7a3d00"), ("#e8defa", "#4a2b8f"),
              ("#fde2ec", "#8a1f4c"), ("#e3e6ea", "#2f3846"), ("#fff3b8", "#6b5400"), ("#d8f0ff", "#0b4f75")],
    "dark":  [("#12382f", "#8fe3c7"), ("#172a55", "#a9c4ff"), ("#4a2c0a", "#ffc98a"), ("#2f2152", "#cbb5ff"),
              ("#4a1a2e", "#ffb3cf"), ("#2a313d", "#c3ccda"), ("#403606", "#f2dc7a"), ("#0c3248", "#8fd3f5")],
}


def _rgb(hex_: str):
    h = hex_.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h[:6]
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb) -> str:
    return "#" + "".join(f"{round(max(0, min(1, v)) * 255):02x}" for v in rgb)


def _mix(a: str, b: str, t: float) -> str:
    """a blended toward b by t (0 = a, 1 = b)."""
    return _hex(tuple(x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))))


def _area_colours(accent: str, dark: bool, n: int = 10) -> list:
    """n colours spread evenly around the accent's hue, at a lightness that reads on the page's background."""
    import colorsys
    h, l, sat = colorsys.rgb_to_hls(*_rgb(accent))
    sat, l = max(0.45, min(0.75, sat)), (0.68 if dark else 0.42)
    return [_hex(colorsys.hls_to_rgb((h + i / n) % 1, l, sat)) for i in range(n)]


def write_theme(cfg: dict, assets: Path) -> None:
    """assets/theme.css: every colour of the page, light and dark, from the config's theme block over the defaults."""
    theme = cfg.get("theme") or {}
    accent = (cfg.get("app") or {}).get("accent")  # older configs: app.accent sets the light accent
    if accent and "accent" not in (theme.get("light") or {}):
        theme = {**theme, "light": {**(theme.get("light") or {}), "accent": accent}}
    blocks = []
    for mode in ("light", "dark"):
        given = theme.get(mode) or {}
        t = {**DEFAULT_THEME[mode], **given}
        t.setdefault("focus", t["accent"])
        if "focus" not in given:
            t["focus"] = t["accent"]
        t.setdefault("accent-soft", _mix(t["accent"], t["bg"], 0.82 if mode == "dark" else 0.85))
        lines = [f"--{k}: {v};" for k, v in t.items()]
        areas = theme.get("areas") or []
        if isinstance(areas, dict):
            areas = list(areas.values())
        # Lanes past the colours given take the ones spread around the accent's hue.
        areas = list(areas) + _area_colours(t["accent"], mode == "dark")[len(areas):]
        lines += [f"--a{i}: {c};" for i, c in enumerate(areas[:10])]
        lines += [f"--tier-{i}-bg: {bg}; --tier-{i}-fg: {fg};" for i, (bg, fg) in enumerate(TIERS[mode])]
        if mode == "light":
            lines += ["--shadow: 0 8px 28px rgb(0 0 0 / 0.18);",
                      "--lift: 0 1px 2px rgb(0 0 0 / 0.05), 0 6px 20px rgb(0 0 0 / 0.06);",
                      "--lift-hi: 0 2px 4px rgb(0 0 0 / 0.08), 0 14px 36px rgb(0 0 0 / 0.14);", "color-scheme: light;"]
        else:
            lines += ["--shadow: 0 8px 28px rgb(0 0 0 / 0.6);",
                      "--lift: 0 1px 2px rgb(0 0 0 / 0.4), 0 8px 24px rgb(0 0 0 / 0.35);",
                      "--lift-hi: 0 2px 6px rgb(0 0 0 / 0.5), 0 18px 44px rgb(0 0 0 / 0.55);", "color-scheme: dark;"]
        blocks.append(lines)
    body = "\n".join("  " + l for l in blocks[0])
    dark = "\n".join("    " + l for l in blocks[1])
    (assets / "theme.css").write_text(
        "/* Generated by scripts/screens_map.py from the config's theme block. Do not edit; change the config. */\n"
        f":root {{\n{body}\n}}\n"
        f"@media (prefers-color-scheme: dark) {{\n  :root:not([data-theme=\"light\"]) {{\n{dark}\n  }}\n}}\n"
        f":root[data-theme=\"dark\"] {{\n{dark}\n}}\n:root[data-theme=\"light\"] {{ color-scheme: light; }}\n")


def exif_orientation(tiff: bytes):
    if len(tiff) < 8 or tiff[:2] not in (b"MM", b"II"):
        return 1
    end = ">" if tiff[:2] == b"MM" else "<"
    ifd = struct.unpack(end + "I", tiff[4:8])[0]
    if ifd + 2 > len(tiff):
        return 1
    count = struct.unpack(end + "H", tiff[ifd:ifd + 2])[0]
    for i in range(count):
        at = ifd + 2 + i * 12
        if at + 12 > len(tiff):
            break
        tag, kind = struct.unpack(end + "HH", tiff[at:at + 4])
        if tag == 0x0112 and kind == 3:
            return struct.unpack(end + "H", tiff[at + 8:at + 10])[0]
    return 1


def png_size(path: Path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", data[16:24])
    at = 8
    while at + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        if kind == b"IDAT":
            break
        if kind == b"eXIf":
            if exif_orientation(data[at + 8:at + 8 + length]) in (5, 6, 7, 8):
                w, h = h, w
            break
        at += 12 + length
    return w, h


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
    # Devices (a phone, a tablet, a watch, a TV, a car screen...): each variant may name one. A device is its own map,
    # so a screen is keyed by device and name, and its parent is looked up on the same device.
    device_ids = list(dict.fromkeys(v.get("device", "") for v in variants))
    multi = len(device_ids) > 1
    labels = {d["id"]: d for d in cfg.get("devices", [])}
    device_ids.sort(key=lambda d: list(labels).index(d) if d in labels else len(labels))
    key = lambda dev, name: f"{dev}:{name}" if multi else name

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
    sizes = {}
    pages = {}
    for v in variants:
        dev = v.get("device", "")
        folder = shots_in / v["dir"]
        if not folder.is_dir():
            print(f"variant {v['id']}: {folder} not found, skipped")
            continue
        listed = set()
        manifest = folder / "manifest.jsonl"
        if manifest.exists():
            listed = {json.loads(l).get("name") for l in manifest.read_text().splitlines() if l.strip()}
        unlisted = []
        for png in sorted(folder.glob("*.png")):
            name = re.sub(r"^\d+-", "", png.stem)
            page = re.fullmatch(r"(.+)-scroll-(\d+|full)", name) or re.fullmatch(r"(.+)-(scrolled)", name)
            if page:
                n = {"scrolled": 1, "full": 0}.get(page.group(2)) if not page.group(2).isdigit() else int(page.group(2))
                pages.setdefault((key(dev, page.group(1)), v["id"]), []).append((n, png))
                continue
            if name not in listed:
                unlisted.append(name)
            k = key(dev, name)
            if k not in screens:
                screens[k] = {"id": name, "group": area_of(name, areas), "from": None, "via": None, "shots": {}}
                if multi:
                    screens[k]["device"] = dev
                order.append(k)
            screens[k]["shots"][v["id"]] = png
            if dev not in sizes:
                sizes[dev] = png_size(png)
            if (dev, v.get("pose", "")) not in sizes:
                sizes[(dev, v.get("pose", ""))] = png_size(png)
        manifest = folder / "manifest.jsonl"
        if manifest.exists():
            for line in manifest.read_text().splitlines():
                if not line.strip():
                    continue
                e = json.loads(line)
                s = screens.get(key(dev, e.get("name")))
                # The first variant that knows a parent wins; the others usually agree.
                if s and s["from"] is None and key(dev, e.get("from")) in screens:
                    s["from"], s["via"] = e["from"], e.get("via")
                # A state of another screen, captured after a fresh launch (an empty list, a rest day): it hangs off
                # that screen with a dashed link instead of starting its own row.
                if s and key(dev, e.get("stateOf")) in screens and e.get("stateOf") != s["id"] and not s.get("state"):
                    s["from"], s["via"], s["state"] = e["stateOf"], None, True
        if unlisted:
            print(f"variant {v['id']}: {len(unlisted)} shots have no manifest line, so no parent: {', '.join(unlisted)}")

    # A root control (a tab tap) starts a new branch at its area; a parent in another area is dropped, so every
    # lane starts with its own first screens.
    for s in screens.values():
        parent = screens.get(key(s.get("device", ""), s["from"])) if s["from"] else None
        if s.get("state") and parent and parent["group"] == s["group"]:
            continue
        s.pop("state", None)
        if (s["via"] or "").startswith(root_via) or (parent and parent["group"] != s["group"]):
            s["from"] = None

    # views.json: "<screen id>" for every device, or "<device>:<screen id>" for one device's own view.
    views = json.loads(views_path.read_text())
    names = {s["id"] for s in screens.values()}
    for name in views:
        if name not in names and name not in screens:
            print(f"views.json: no screen called {name}")
    for k, s in screens.items():
        view = views.get(k if multi else f"{s.get('device', '')}:{s['id']}") or views.get(s["id"])
        if view:
            s["view"] = view
    unlinked = [k for k in order if "view" not in screens[k]]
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

    try:
        from stitch import stitch
    except ImportError:
        stitch = None
    full = stacked = failed = short = 0
    for (k, vid), found in sorted(pages.items()):
        s = screens.get(k)
        if not s or vid not in s["shots"]:
            continue
        dest = shots_out / vid / f"{s['id']}-full.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        ready = [p for n, p in found if n == 0]
        if ready:
            shutil.copy2(ready[0], dest)
            s.setdefault("full", {})[vid] = dest.relative_to(out).as_posix()
            full += 1
            continue
        found = [p for _, p in sorted(found)]
        top = out / s["shots"][vid]
        result = stitch([top, *found], dest) if stitch else None
        if result:
            s.setdefault("full", {})[vid] = dest.relative_to(out).as_posix()
            full += 1
            continue
        if result is False:
            short += 1
            continue
        failed += bool(stitch)
        kept = []
        for i, png in enumerate(found, 1):
            page_dest = shots_out / vid / f"{s['id']}-page-{i}.png"
            shutil.copy2(png, page_dest)
            kept.append(page_dest.relative_to(out).as_posix())
        s.setdefault("pages", {})[vid] = [s["shots"][vid], *kept]
        stacked += 1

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
        "aspect": list(sizes[device_ids[0]]) if sizes.get(device_ids[0]) else None,
        "areas": [{k: a[k] for k in ("name", "color") if k in a} for a in used],
        "variants": [{k: v[k] for k in ("id", "group", "groupLabel", "mode", "label", "device", "pose") if k in v} for v in variants],
        "screens": [screens[n] for n in order],
    }
    if multi:
        data["devices"] = [{"id": d, "label": labels.get(d, {}).get("label", d),
                            "aspect": list(sizes[d]) if sizes.get(d) else None} for d in device_ids if d in sizes]
    # Poses (closed, open portrait, open landscape...): per device, in config order, each with its own shot size.
    pose_labels = {p["id"]: p for p in cfg.get("poses", [])}
    poses = []
    for v in variants:
        pose, dev = v.get("pose"), v.get("device", "")
        if pose and not any(p["id"] == pose and p.get("device", "") == (dev if multi else "") for p in poses):
            entry = {"id": pose, "label": pose_labels.get(pose, {}).get("label", pose)}
            if multi:
                entry["device"] = dev
            if sizes.get((dev, pose)):
                entry["aspect"] = list(sizes[(dev, pose)])
            poses.append(entry)
    poses.sort(key=lambda p: list(pose_labels).index(p["id"]) if p["id"] in pose_labels else len(pose_labels))
    if poses:
        data["poses"] = poses
    write_theme(cfg, assets)
    colours = [a["color"].lower() for a in used if a.get("color")]
    if len(colours) != len(set(colours)):
        print("warning: several areas share a lane colour; give each area its own colour (shades of a shared hue are fine)")
    if full or stacked or short:
        print(f"full length: {full} stitched, {stacked} shown as stacked pages, {short} with nothing below the first shot"
              + (f" ({failed} did not line up)" if failed else " (install Pillow to stitch them)" if not stitch else ""))
    (assets / "screens.js").write_text("// Generated by scripts/screens_map.py. Do not edit.\nwindow.SCREEN_MAP = " + json.dumps(data, indent=1) + ";\n")
    print(f"{os.path.relpath(assets / 'screens.js', root)}: {len(order)} screens, {copied} screenshots copied")
    if not order:
        sys.exit("no screenshots found: check config shots and variants[].dir")


if __name__ == "__main__":
    main()
