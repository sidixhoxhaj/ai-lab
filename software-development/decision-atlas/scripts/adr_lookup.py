#!/usr/bin/env python3
"""Find the ADRs that apply to a file, from the "By area" table in the ADR index.

  adr_lookup.py FILE [FILE ...]   print the areas and ADRs for each file
  adr_lookup.py --check           check the index: ADRs not mapped, globs that match nothing
  adr_lookup.py --hook            Claude Code PreToolUse hook: reads the tool call on stdin,
                                  adds the file's ADRs to Claude's context once per area per session
  adr_lookup.py --reset           Claude Code SessionStart hook (matcher "compact"): forgets which areas
                                  were shown, so the ADRs come back after the context is summarised

Options: --root DIR (project root, default: $CLAUDE_PROJECT_DIR or the current folder),
         --index FILE (default: the first of docs/adr/README.md, doc/adr/README.md,
         docs/decisions/README.md, adr/README.md).

Python 3 standard library only.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

INDEX_CANDIDATES = ["docs/adr/README.md", "doc/adr/README.md", "docs/decisions/README.md", "adr/README.md"]
AREA_HEADING = re.compile(r"^#{2,4}\s+By area\s*$", re.IGNORECASE)
ADR_NUMBER = re.compile(r"\b(\d{3,5})\b")
SKIP_DIRS = {".git", "node_modules", "build", "DerivedData", ".build", "Pods", "dist", ".venv"}


def find_index(root, given):
    if given:
        path = (root / given) if not Path(given).is_absolute() else Path(given)
        return path if path.is_file() else None
    for candidate in INDEX_CANDIDATES:
        path = root / candidate
        if path.is_file():
            return path
    return None


def glob_to_regex(pattern):
    """`**` crosses folders, `*` and `?` stay inside one, `{a,b}` is either."""
    out, i = "", 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif c == "*":
            out += "[^/]*"
            i += 1
        elif c == "?":
            out += "[^/]"
            i += 1
        elif c == "{":
            end = pattern.find("}", i)
            if end == -1:
                out += re.escape(c)
                i += 1
            else:
                alternatives = [glob_to_regex(p).pattern[1:-1] for p in pattern[i + 1:end].split(",")]
                out += "(?:" + "|".join(alternatives) + ")"
                i = end + 1
        else:
            out += re.escape(c)
            i += 1
    return re.compile("^" + out + "$")


def split_row(line):
    cells = line.strip().strip("|").split("|")
    return [c.strip() for c in cells]


def split_globs(cell):
    """Split on commas and spaces outside {...}, so `src/{a,b}/*.ts` stays one glob."""
    globs, current, depth = [], "", 0
    for c in cell.replace("`", " "):
        if c == "{":
            depth += 1
        elif c == "}":
            depth = max(0, depth - 1)
        if depth == 0 and (c == "," or c.isspace()):
            if current:
                globs.append(current)
            current = ""
        else:
            current += c
    if current:
        globs.append(current)
    return globs


def parse_areas(index_text):
    """Rows of the first table under a "By area" heading: Area | Paths | ADRs [| Note]."""
    areas, in_section, header_seen = [], False, False
    for line in index_text.splitlines():
        if AREA_HEADING.match(line):
            in_section, header_seen = True, False
            continue
        if not in_section:
            continue
        if line.startswith("#"):
            break
        if not line.strip().startswith("|"):
            if header_seen and areas:
                break
            continue
        cells = split_row(line)
        if not header_seen:
            header_seen = True
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if len(cells) < 3:
            continue
        name = cells[0].strip("*` ")
        globs = split_globs(cells[1])
        adrs = ADR_NUMBER.findall(cells[2])
        note = cells[3] if len(cells) > 3 else ""
        areas.append({"name": name, "globs": globs, "regex": [glob_to_regex(g) for g in globs], "adrs": adrs, "note": note})
    return areas


def adr_files(adr_dir):
    files = {}
    for path in sorted(adr_dir.glob("*.md")):
        m = re.match(r"^(\d{3,5})[-_ .]", path.name)
        if m:
            files[m.group(1).lstrip("0") or "0"] = path
    return files


def adr_summary(path):
    title, status = path.stem, ""
    try:
        for line in path.read_text(encoding="utf-8").splitlines()[:25]:
            if line.startswith("# ") and title == path.stem:
                title = line[2:].strip()
            m = re.match(r"^\**\s*Status\s*:?\**\s*:?\s*(.+)$", line.strip(), re.IGNORECASE)
            if m and not status:
                status = m.group(1).strip()
                status = re.split(r"\.\s|;\s", status)[0].rstrip(".")
                if len(status) > 70:
                    status = status[:69].rstrip() + "…"
    except OSError:
        pass
    return title, status


def relative(root, file):
    path = Path(file)
    if path.is_absolute():
        try:
            path = path.resolve().relative_to(root.resolve())
        except ValueError:
            return None
    return path.as_posix().lstrip("./") if path.as_posix().startswith("./") else path.as_posix()


def matching_areas(areas, rel):
    return [a for a in areas if any(r.match(rel) for r in a["regex"])]


def describe(root, index, areas, files_by_number, rel):
    hits = matching_areas(areas, rel)
    if not hits:
        return None, []
    lines, seen = [f"{rel}"], []
    for area in hits:
        note = f" ({area['note']})" if area["note"] else ""
        lines.append(f"  area: {area['name']}{note}")
        for number in area["adrs"]:
            key = number.lstrip("0") or "0"
            if key in seen:
                continue
            seen.append(key)
            path = files_by_number.get(key)
            if path is None:
                lines.append(f"    ADR {number}: no file found")
                continue
            title, status = adr_summary(path)
            status_text = f" [{status}]" if status else ""
            lines.append(f"    {path.relative_to(root).as_posix()}: {title}{status_text}")
    return "\n".join(lines), [a["name"] for a in hits]


def load(args):
    root = Path(args.root or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    index = find_index(root, args.index)
    if index is None:
        return root, None, [], {}
    areas = parse_areas(index.read_text(encoding="utf-8"))
    return root, index, areas, adr_files(index.parent)


def cmd_lookup(args):
    root, index, areas, files = load(args)
    if index is None:
        print("No ADR index found. Set one up: see the decision-atlas skill, Setup.", file=sys.stderr)
        return 2
    if not areas:
        print(f"{index.relative_to(root)} has no 'By area' table. Set one up: see the decision-atlas skill, Setup.", file=sys.stderr)
        return 2
    for file in args.files:
        rel = relative(root, file)
        if rel is None:
            print(f"{file}: outside the project")
            continue
        text, _ = describe(root, index, areas, files, rel)
        print(text if text else f"{rel}: no area in the index. Add it, or note why it has none.")
    return 0


def walk_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d in (".claude", ".github")]
        for name in filenames:
            yield (Path(dirpath) / name).relative_to(root).as_posix()


def cmd_check(args):
    root, index, areas, files = load(args)
    if index is None or not areas:
        print("No ADR index with a 'By area' table found.", file=sys.stderr)
        return 2
    problems = 0
    mapped = {n.lstrip("0") or "0" for a in areas for n in a["adrs"]}
    for key, path in sorted(files.items(), key=lambda kv: int(kv[0])):
        if key in mapped:
            continue
        _, status = adr_summary(path)
        if re.search(r"supersed|deprecat|rejected|withdrawn|folded into|history", status, re.IGNORECASE) and not re.match(r"accepted", status, re.IGNORECASE):
            continue
        print(f"not mapped: {path.name} [{status or 'no status'}]")
        problems += 1
    for area in areas:
        for number in area["adrs"]:
            if (number.lstrip("0") or "0") not in files:
                print(f"missing file: area '{area['name']}' lists ADR {number}")
                problems += 1
    all_files = list(walk_files(root))
    for area in areas:
        for glob, regex in zip(area["globs"], area["regex"]):
            if not any(regex.match(f) for f in all_files):
                print(f"matches nothing: area '{area['name']}' path {glob}")
                problems += 1
    print(f"{len(areas)} areas, {len(files)} ADR files, {problems} problem(s).")
    return 1 if problems else 0


def seen_path(session_id):
    session = re.sub(r"[^A-Za-z0-9_-]", "", str(session_id or "nosession"))[:80]
    return Path(tempfile.gettempdir()) / f"decision-atlas-{session}.json"


def cmd_reset(args):
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    try:
        seen_path(event.get("session_id")).unlink()
    except OSError:
        pass
    return 0


def cmd_hook(args):
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    tool_input = event.get("tool_input") or {}
    file = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not file:
        return 0
    if args.root is None and event.get("cwd") and not os.environ.get("CLAUDE_PROJECT_DIR"):
        args.root = event["cwd"]
    root, index, areas, files = load(args)
    if index is None or not areas:
        return 0
    rel = relative(root, file)
    if rel is None or rel.startswith(index.parent.relative_to(root).as_posix() + "/"):
        return 0
    text, names = describe(root, index, areas, files, rel)
    if not text:
        return 0
    # Remind once per area per session, so repeated edits stay quiet.
    seen_file = seen_path(event.get("session_id"))
    try:
        seen = set(json.loads(seen_file.read_text()))
    except (OSError, ValueError):
        seen = set()
    new = [n for n in names if n not in seen]
    if not new:
        return 0
    try:
        seen_file.write_text(json.dumps(sorted(seen | set(new))))
    except OSError:
        pass
    message = ("ADRs for this file (decision-atlas). Read any you have not read this session before the change, "
               "and stop and ask if the change goes against one. Write no comments in the code: what a comment "
               "would say goes as a line into the area's ADR.\n" + text)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": message}}))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*")
    parser.add_argument("--root")
    parser.add_argument("--index")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--hook", action="store_true")
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    if args.hook:
        return cmd_hook(args)
    if args.reset:
        return cmd_reset(args)
    if args.check:
        return cmd_check(args)
    if not args.files:
        parser.print_help()
        return 2
    return cmd_lookup(args)


if __name__ == "__main__":
    sys.exit(main())
