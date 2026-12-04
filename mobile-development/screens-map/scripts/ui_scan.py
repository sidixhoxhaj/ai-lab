#!/usr/bin/env python3
"""Scans an app's source for which shared components each screen view uses, and writes <output>/assets/ui.js.

    ui_scan.py --config screens-map.config.json [--root PROJECT_ROOT]

It reads the shared component library (the "component_roots"; a folder name can give the tier), then reads the app
source ("source_roots") and, for each screen view (a view whose name ends in one of "screen_suffixes", or is listed
in "extra_screens"), records the shared components it uses IN THE ORDER THEY FIRST APPEAR IN ITS CODE, its frame
(the first "frames" entry whose call appears in it), and "parts": the screen's own sub-views, for a screen that
uses no shared components. A private sub-view a screen refers to is read at the place it is referenced, so its
components slot in there. Other screens it mentions are not followed.

It is a text scan, not a parser. It misses: a name used only through a type alias, generic argument or a stored
closure; two types with the same name in different places (their code is merged); helper functions it cannot see.
Say so to the user when the result looks thin.

Adapters (one class each, below): swiftui, compose, react, flutter. To add a platform, subclass Adapter, set
`globs`, implement `strip`, `public_components` and `declarations`, and register it in ADAPTERS.

Python 3 standard library only.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

DEFAULT_TIERS = [
    {"id": "atom", "label": "Atoms"}, {"id": "molecule", "label": "Molecules"}, {"id": "organism", "label": "Organisms"},
    {"id": "template", "label": "Templates"}, {"id": "modifier", "label": "Modifiers"}, {"id": "helper", "label": "Helpers"},
]


# ----------------------------------------------------------------------------------------------- text helpers
def strip_c(text: str, single_quotes: bool = False, backticks: bool = False) -> str:
    """Removes comments and the inside of string literals, so a word in a string or comment is not a use."""
    text = re.sub(r'"""[\s\S]*?"""', '""', text)
    text = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', text)
    if single_quotes:
        text = re.sub(r"'(?:\\.|[^'\\\n])*'", "''", text)
    if backticks:
        text = re.sub(r"`(?:\\.|[^`\\])*`", "``", text)
    text = re.sub(r"/\*[\s\S]*?\*/", "", text)
    return re.sub(r"(?<!:)//[^\n]*", "", text)


def block(text: str, i: int, open_c: str = "{", close_c: str = "}") -> str:
    """The text between the bracket at text[i] and its match."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == open_c:
            depth += 1
        elif text[j] == close_c:
            depth -= 1
            if depth == 0:
                return text[i + 1:j]
    return text[i + 1:]


# ----------------------------------------------------------------------------------------------- adapters
class Adapter:
    """What differs per UI framework. Names ending in "()" are modifiers / extension functions."""
    globs: tuple = ()

    def strip(self, text: str) -> str:
        return strip_c(text)

    def public_components(self, text: str) -> list:
        """[name, ...] a component library file offers. A modifier is written "name()"."""
        raise NotImplementedError

    def declarations(self, text: str) -> list:
        """[{"name", "is_view", "body"}, ...] for every view-like declaration in an app source file.
        The body of two declarations with the same name is merged by the caller."""
        raise NotImplementedError


class SwiftUI(Adapter):
    globs = ("*.swift",)
    # Only types that draw something are components; tokens, icon enums, data and logic types are not.
    VIEWISH = re.compile(r"\b(View|ViewModifier|Shape|InsettableShape|\w*Style|Layout)\b")
    DECL = re.compile(r"^[ \t]*(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:public|private|fileprivate|internal|final|indirect)\s+)*(struct|class|enum|extension)\s+(\w+)([^{]*)\{", re.M)

    def public_components(self, text):
        out = []
        conforms = {m.group(1) for m in re.finditer(r"^(?:public\s+)?extension\s+(\w+)\s*:([^{]*)", text, re.M)
                    if self.VIEWISH.search(m.group(2))}
        for m in re.finditer(r"^public\s+(?:final\s+)?(?:struct|class|enum)\s+(\w+)([^{]*)", text, re.M):
            if self.VIEWISH.search(m.group(2)) or m.group(1) in conforms:
                out.append(m.group(1))
        for m in re.finditer(r"^public\s+extension\s+View\b[^{]*\{", text, re.M):
            body = block(text, m.end() - 1)
            out += [f.group(1) + "()" for f in re.finditer(r"^    (?:@\w+\s+)*(?:public\s+)?func\s+(\w+)", body, re.M)]
        out += [m.group(1) + "()" for m in re.finditer(r"^public\s+func\s+(\w+)", text, re.M)]
        return out

    def declarations(self, text):
        out = []
        for m in self.DECL.finditer(text):
            kind, name, tail = m.groups()
            out.append({"name": name, "is_view": kind != "extension" and bool(re.search(r"\bView\b", tail)),
                        "body": block(text, m.end() - 1), "type": kind != "extension"})
        return out


class Compose(Adapter):
    """Jetpack Compose: a component is a public @Composable fun; a modifier is `fun Modifier.name(...)`."""
    globs = ("*.kt",)
    FUN = re.compile(r"((?:@\w+(?:\([^)]*\))?\s+)*)((?:(?:public|private|internal|inline|actual|expect)\s+)*)fun\s+(?:<[^>]*>\s*)?(?:(Modifier)\.)?(\w+)\s*\(", re.M)

    def _funs(self, text):
        for m in self.FUN.finditer(text):
            annotations, mods, receiver, name = m.groups()
            paren = m.end() - 1
            params = block(text, paren, "(", ")")
            after = paren + len(params) + 2
            rest = text[after:]
            brace = re.match(r"\s*(?::\s*[\w.<>?, ]+)?\s*\{", rest)
            if brace:
                body = block(text, after + brace.end() - 1)
            else:  # expression body: up to the next declaration
                nxt = re.search(r"\n(?:@Composable|(?:private |internal |public )?fun |(?:private |internal |public )?class )", rest)
                body = rest[: nxt.start()] if nxt else rest
            yield {"composable": "Composable" in annotations, "private": "private" in mods, "internal": "internal" in mods,
                   "modifier": bool(receiver), "name": name, "body": body, "params": params}

    def public_components(self, text):
        out = []
        for f in self._funs(text):
            if f["private"]:
                continue
            if f["modifier"]:
                out.append(f["name"] + "()")
            elif f["composable"]:
                out.append(f["name"])
        return out

    def declarations(self, text):
        return [{"name": f["name"], "is_view": f["composable"], "body": f["params"] + "\n" + f["body"], "type": True}
                for f in self._funs(text) if f["composable"] and not f["modifier"]]


class React(Adapter):
    """React / React Native: a component is a capitalised exported function or const; uses are JSX tags."""
    globs = ("*.jsx", "*.tsx", "*.js", "*.ts")

    def strip(self, text):
        return strip_c(text, single_quotes=True, backticks=True)

    def public_components(self, text):
        out = []
        for m in re.finditer(r"^export\s+(?:default\s+)?(?:function\s+([A-Z]\w*)|(?:const|class)\s+([A-Z]\w*))", text, re.M):
            out.append(m.group(1) or m.group(2))
        return out

    def declarations(self, text):
        out = []
        for m in re.finditer(r"^(?:export\s+)?(?:default\s+)?(?:function\s+([A-Z]\w*)\s*\([^)]*\)[^{]*\{|(?:const|let)\s+([A-Z]\w*)\s*(?::[^=]+)?=[^{;]*=>\s*\{|(?:const|let)\s+([A-Z]\w*)\s*=\s*\([^)]*\)\s*=>\s*\()", text, re.M):
            name = m.group(1) or m.group(2) or m.group(3)
            open_i = m.end() - 1
            body = block(text, open_i, "(", ")") if text[open_i] == "(" else block(text, open_i)
            out.append({"name": name, "is_view": True, "body": body, "type": True})
        return out


class Flutter(Adapter):
    """Flutter: a widget is a class extending StatelessWidget / StatefulWidget (a private `_Name` is a sub-view)."""
    globs = ("*.dart",)

    def strip(self, text):
        return strip_c(text, single_quotes=True)

    CLS = re.compile(r"^(?:abstract\s+)?class\s+(\w+)\s+extends\s+(\w*(?:Widget|State<\w+>))[^{]*\{", re.M)

    def public_components(self, text):
        return [m.group(1) for m in self.CLS.finditer(text) if not m.group(1).startswith("_") and "State<" not in m.group(2)]

    def declarations(self, text):
        out = []
        for m in self.CLS.finditer(text):
            name, base = m.groups()
            body = block(text, m.end() - 1)
            if "State<" in base:  # the State class of a StatefulWidget carries the build method: fold it into the widget
                name = re.sub(r"State$", "", name.lstrip("_"))
            out.append({"name": name, "is_view": True, "body": body, "type": True})
        return out


ADAPTERS = {"swiftui": SwiftUI, "compose": Compose, "react": React, "flutter": Flutter}


# ----------------------------------------------------------------------------------------------- scan
def files(base: Path, adapter: Adapter):
    for g in adapter.globs:
        yield from base.rglob(g)


def rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def collect_components(cfg: dict, root: Path, adapter: Adapter) -> dict:
    comps: dict = {}
    for entry in cfg.get("component_roots", []):
        base = root / entry["path"]
        if not base.is_dir():
            print(f"warning: component root {entry['path']} not found", file=sys.stderr)
            continue
        folders = entry.get("tier_by_folder", {})
        for path in sorted(files(base, adapter)):
            parts = path.relative_to(base).parts
            if parts[0] in entry.get("exclude_folders", []):
                continue
            tier = folders.get(parts[0], entry.get("default_tier", "helper")) if len(parts) > 1 else entry.get("default_tier", "helper")
            for name in adapter.public_components(adapter.strip(path.read_text(errors="ignore"))):
                comps.setdefault(name, {"tier": tier, "file": rel(path, root)})
    for entry in cfg.get("extra_component_files", []):
        path = root / entry["path"]
        if path.exists():
            for name in adapter.public_components(adapter.strip(path.read_text(errors="ignore"))):
                comps.setdefault(name, {"tier": entry.get("tier", "helper"), "file": rel(path, root)})
    # A modifier outside the tier folders gets its own tier, when the config names one.
    mod_tier = cfg.get("modifier_tier")
    if mod_tier:
        for name, comp in comps.items():
            if name.endswith("()") and comp["tier"] == cfg.get("default_tier_for_modifiers", "helper"):
                comp["tier"] = mod_tier
    for name in cfg.get("ignore_components", []):
        comps.pop(name, None)
    return comps


def ordered_uses(root_name: str, comps: dict, text_of: dict, known: set, roots: set, views: set):
    out: list = []
    parts: list = []
    seen = {root_name}

    def walk(name: str) -> None:
        for m in re.finditer(r"\b([A-Za-z_]\w*)\b(\()?", text_of[name]):
            word, call = m.group(1), m.group(2)
            key = word + "()" if call and word + "()" in comps else (word if word in comps else None)
            if key:
                if key not in out:
                    out.append(key)
            elif word in known and word not in seen and word not in roots:
                seen.add(word)
                if word in views:
                    parts.append(word)
                walk(word)

    walk(root_name)
    return out, seen, parts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", required=True, help="screens-map.config.json")
    ap.add_argument("--root", default=".", help="project root; paths in the config are relative to it")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    cfg_all = json.loads(Path(args.config).read_text())
    cfg = cfg_all.get("scan", {})
    adapter = ADAPTERS[cfg.get("adapter", "swiftui")]()
    out_path = root / cfg_all.get("output", "screens-map") / "assets" / "ui.js"

    comps = collect_components(cfg, root, adapter)
    text_of: dict = {}
    file_of: dict = {}
    is_view: set = set()
    for src in cfg.get("source_roots", ["."]):
        for path in sorted(files(root / src, adapter)):
            for d in adapter.declarations(adapter.strip(path.read_text(errors="ignore"))):
                text_of[d["name"]] = text_of.get(d["name"], "") + "\n" + d["body"]
                if d.get("type") and d["name"] not in file_of:
                    file_of[d["name"]] = rel(path, root)
                if d["is_view"]:
                    is_view.add(d["name"])
    suffixes = tuple(cfg.get("screen_suffixes", ["Screen", "Page"]))
    # Every view named in views.json is a screen view too: the tour reached it, whatever its name ends in.
    views_json = root / cfg_all.get("output", "screens-map") / "views.json"
    linked = set(json.loads(views_json.read_text()).values()) if views_json.exists() else set()
    extra = set(cfg.get("extra_screens", [])) | linked
    roots = {n for n in is_view if (n.endswith(suffixes) or n in extra) and n not in comps}
    known = set(text_of) - set(cfg.get("not_followed", ["View", "Theme"]))
    frames = cfg.get("frames", [])
    default_frame = cfg.get("default_frame", "Own layout")
    views = {}
    for name in sorted(roots):
        used, seen, parts = ordered_uses(name, comps, text_of, known, roots, is_view)
        body = "\n".join(text_of[n] for n in seen)
        frame = next((label for call, label in frames if re.search(r"\b" + re.escape(call) + r"\b", body)), default_frame)
        views[name] = {"file": file_of.get(name, ""), "frame": frame, "uses": used, "parts": parts}
    # A name nearly every screen uses (a token, a base wrapper) tells nothing; leave it out and say so.
    share = cfg.get("max_share", 0.8)
    if views and share < 1:
        count = {}
        for v in views.values():
            for n in v["uses"]:
                count[n] = count.get(n, 0) + 1
        common = sorted(n for n, c in count.items() if c > share * len(views))
        for n in common:
            comps.pop(n, None)
        for v in views.values():
            v["uses"] = [n for n in v["uses"] if n not in common]
        if common:
            print(f"left out, used by over {share:.0%} of screens: {', '.join(common)} (scan.max_share)")
    missing = sorted(linked - set(views))
    if missing:
        print(f"views.json names not found in the source: {', '.join(missing)}", file=sys.stderr)
    unused = sorted(n for n in comps if not any(n in v["uses"] for v in views.values()))
    if unused:
        print(f"{len(unused)} components no screen uses: {', '.join(unused)}")
    frames_count = {}
    for v in views.values():
        frames_count[v["frame"]] = frames_count.get(v["frame"], 0) + 1
    print("frames: " + ", ".join(f"{k} {n}" for k, n in sorted(frames_count.items(), key=lambda x: -x[1])))
    if views and frames_count.get(default_frame, 0) > 0.3 * len(views):
        print(f"warning: {frames_count[default_frame]} of {len(views)} screens fall to '{default_frame}'; "
              "check scan.frames against the layout helpers the code calls")
    tiers = cfg.get("tiers", DEFAULT_TIERS)
    used_tiers = {c["tier"] for c in comps.values()}
    for t in sorted(used_tiers - {t["id"] for t in tiers}):  # a tier the config did not list still gets a tab
        tiers = tiers + [{"id": t, "label": t.capitalize()}]
    data = {"date": date.today().isoformat(), "tiers": tiers, "wrappers": cfg.get("wrappers"), "components": comps, "views": views}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("// Generated by scripts/ui_scan.py. Do not edit.\nwindow.UI_MAP = " + json.dumps(data, indent=1) + ";\n")
    shown = rel(out_path, root) if out_path.is_relative_to(root) else out_path
    print(f"{shown}: {len(comps)} components, {len(views)} views")
    if not views:
        print("no screen views found: check scan.source_roots and scan.screen_suffixes", file=sys.stderr)


if __name__ == "__main__":
    main()
