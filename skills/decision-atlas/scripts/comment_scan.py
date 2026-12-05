#!/usr/bin/env python3
"""Harvest a repo's comments into ADRs, area by area.

  comment_scan.py scan                 every comment block -> DIR/comments.jsonl, DIR/summary.md
  comment_scan.py areas [--split N]    propose areas (path sets) from the repo's layout -> DIR/areas.json, areas.md
  comment_scan.py split                one batch of comments per area -> DIR/batches/*.jsonl, batches/index.md
  comment_scan.py merge                DIR/plans/*.json (one per batch, from the sorters) -> DIR/plan.json
  comment_scan.py report [PLAN]        plan -> DIR/proposal.md for the user to review
  comment_scan.py apply [PLAN]         delete the comments the plan moves or deletes, if unchanged since the scan
  comment_scan.py table [PLAN]         print "By area" rows from areas.json and the plan
  comment_scan.py ratchet [--init]     fail when a file has more comments than the committed baseline;
                                       lower the baseline when counts drop (the lint rule, for CI and pre-commit)

Every command takes --out DIR (default .decision-atlas/ at the project root; git-ignore it) and --root.
PLAN defaults to DIR/plan.json. areas.json is meant to be edited (rename, merge, split areas) before split.

DIR defaults to .decision-atlas/ at the project root (git-ignore it). --root sets the project root
(default: $CLAUDE_PROJECT_DIR or the current folder). Python 3 standard library only.

plans/<batch>.json (one per batch, from the sorters; merge combines them into plan.json):
  {
    "adrs":   [{"file": "docs/adr/0007-area-checkout.md",         // an area's ADR, from areas.json
                "decisions": ["Prices come from the server, never the client (owner, 2025-01-20)"],
                "from": ["c00012", "c00345"]}],                  // the comments that said it
    "move":   ["c00012", "c00345"],     // its knowledge is in an ADR above; the comment is deleted
    "delete": ["c00020"],               // tautology: repeats the code or the name; deleted
    "stale":  ["c00027"],               // no longer true (names code that is gone, says what the code no
                                        // longer does); deleted, never moved
    "excuse": ["c00030"],               // excuses a hack; deleted, and an entry in "issues" asks for the fix
    "keep":   ["c00031"],               // a tool needs it (directive, generated marker); it stays
    "issues": [{"title": "Replace the retry sleep with backoff", "fix": "what the right version does",
                "from": ["c00030"]}],    // one per hack; filed in the project's tracker or backlog
    "questions": ["c00044 and c00102 disagree on ..."]
  }

areas.json: [{"name": "src/features/checkout", "globs": ["src/features/checkout/**"],
              "adr": "docs/adr/0007-area-checkout.md" or "docs/adr/NEW-area-checkout.md"}]
One area, one ADR. A file can sit in several areas (its feature, a wide area like "All UI", Project).
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

C_STYLE = {".swift", ".kt", ".kts", ".java", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".go", ".c", ".h",
           ".m", ".mm", ".cc", ".cpp", ".hpp", ".cs", ".dart", ".rs", ".scala", ".php", ".groovy", ".gradle",
           ".css", ".scss", ".less", ".proto"}
HASH_STYLE = {".py", ".rb", ".sh", ".bash", ".zsh", ".yml", ".yaml", ".toml", ".r", ".pl", ".ex", ".exs",
              ".tf", ".cmake", ".mk"}
HASH_NAMES = {"Makefile", "Dockerfile", "Gemfile", "Podfile", "Fastfile", "Brewfile", "Rakefile"}
DASH_STYLE = {".sql", ".lua", ".hs"}
SKIP_DIRS = {".git", "node_modules", "build", "DerivedData", ".build", "Pods", "dist", ".venv", "venv",
             "vendor", "third_party", "Carthage", ".gradle", ".dart_tool", "target", ".next", "coverage",
             ".decision-atlas", "__pycache__"}

SKIP_LINE = re.compile(r"^(MARK:|swiftlint:|swiftformat:|eslint-|prettier-|@ts-|tslint:|noqa|type:|pylint:|"
                       r"fmt:|nolint|go:|\+build|region|endregion|#region|#endregion|-\*-|sourcery:|periphery:|"
                       r"istanbul |c8 |NOSONAR|clang-format|NS_ASSUME)", re.IGNORECASE)
LICENSE = re.compile(r"licen[cs]e|copyright|SPDX-|\(c\) \d{4}", re.IGNORECASE)
TODO = re.compile(r"^\s*(TODO|FIXME|HACK|XXX)\b", re.IGNORECASE)
EXCUSE = re.compile(r"\b(hack|hacky|workaround|work around|for now|temporar(?:y|ily)|quick fix|kludge|"
                    r"band-?aid|not ideal|ideally|should (?:really )?be|until we|for the time being|good enough|"
                    r"ugly|cheat|fixme|xxx|doesn'?t work otherwise|no idea why|for some reason|magic)\b",
                    re.IGNORECASE)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
NAMED = re.compile(r"`([A-Za-z_][\w.]*)(?:\(\))?`|\b([a-z]+[A-Z]\w*|[A-Z][a-z0-9]+[A-Z]\w*|[a-z]\w*_\w+)(?:\(\))?")
DELETE_KEYS = ("delete", "stale", "excuse")
BASELINE = ".comment-baseline.json"
SIGNALS = {
    "rule": re.compile(r"\b(never|always|only|must|do not|don't|instead of|not allowed|rule|on purpose|"
                       r"deliberately|by design|on its own|stays?)\b", re.IGNORECASE),
    "reason": re.compile(r"\b(because|so that|so the|otherwise|or else|to avoid|which is why)\b", re.IGNORECASE),
    "who": re.compile(r"\b(user|owner|person asked|decided|agreed|chose|approved|requested)\b", re.IGNORECASE),
    "ref": re.compile(r"\b(ADR[ -]?\d+|AGENTS\.md|CLAUDE\.md|CONTRIBUTING|RFC ?\d+|guideline|spec|design|mock|ticket|issue #?\d+|rule \d+)\b", re.IGNORECASE),
    "date": re.compile(r"\b20\d\d-\d\d-\d\d\b|\b\d{1,2}/\d{1,2}/20\d\d\b"),
}
DECL = re.compile(r"\b(func|var|let|case|class|struct|enum|protocol|extension|actor|typealias|def|function|"
                  r"const|interface|type|fun|val|object|init|static|public|private|internal|fileprivate|open)\b"
                  r"[^\w]*(?:[\w<>.@]+\s+)*?([A-Za-z_]\w*)")
STOP = {"the", "a", "an", "of", "this", "that", "is", "are", "for", "to", "in", "on", "and", "or", "it", "its",
        "returns", "return", "get", "gets", "set", "sets", "value", "property", "function", "method", "with"}


def project_root(given):
    return Path(given or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


def syntax_for(path):
    if path.name in HASH_NAMES:
        return "hash"
    ext = path.suffix.lower()
    if ext in C_STYLE:
        return "c"
    if ext in HASH_STYLE:
        return "hash"
    if ext in DASH_STYLE:
        return "dash"
    return None


def list_files(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard"],
                             capture_output=True, text=True, check=True).stdout.splitlines()
        files = out
    except (OSError, subprocess.CalledProcessError):
        files = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
            files += [(Path(dirpath) / f).relative_to(root).as_posix() for f in filenames]
    for rel in files:
        parts = rel.split("/")
        if any(p in SKIP_DIRS for p in parts[:-1]) or rel.startswith(".claude/"):
            continue
        path = root / rel
        if syntax_for(path) and path.is_file():
            yield rel, path


def code_and_comment(line, syntax, state):
    """Split one line into (code, comment, comment_column). `state` carries an open block comment or a
    multi-line string across lines."""
    i, n, code = 0, len(line), ""
    if state.get("block"):
        end = line.find("*/")
        if end == -1:
            return "", line, 0
        state["block"] = False
        rest_code, rest_comment, col = code_and_comment(line[end + 2:], syntax, state)
        return rest_code, line[:end + 2] + (rest_comment or ""), 0
    if state.get("triple"):
        end = line.find(state["triple"])
        if end == -1:
            return line, None, None
        quote = state.pop("triple")
        rest_code, rest_comment, col = code_and_comment(line[end + len(quote):], syntax, state)
        return line[:end + len(quote)] + rest_code, rest_comment, (None if col is None else col + end + len(quote))
    quote = None
    while i < n:
        c = line[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
            i += 1
            continue
        for triple in ('"""', "'''", "```"):
            if line.startswith(triple, i) and (syntax != "c" or triple == '"""'):
                close = line.find(triple, i + 3)
                if close == -1:
                    state["triple"] = triple
                    return line, None, None
                i = close + 3
                break
        else:
            if c in "\"'`" and not (syntax == "c" and c == "'" and line[i - 1:i].isalnum()):
                quote = c
            elif syntax == "c" and line.startswith("//", i):
                return line[:i], line[i:], i
            elif syntax == "c" and line.startswith("/*", i):
                end = line.find("*/", i + 2)
                if end == -1:
                    state["block"] = True
                    return line[:i], line[i:], i
                if line[:i].strip() == "" and line[end + 2:].strip() == "":
                    return "", line[i:], i
                i = end + 2
                continue
            elif syntax == "hash" and c == "#" and not (i > 0 and line[i - 1] in "$\\{"):
                return line[:i], line[i:], i
            elif syntax == "dash" and line.startswith("--", i):
                return line[:i], line[i:], i
            i += 1
            continue
    return line, None, None


def strip_marks(text):
    text = re.sub(r"^\s*(///?|/\*\*?|\*/|\*|#+|--)\s?", "", text)
    return re.sub(r"\s*\*/\s*$", "", text).strip()


def words(text):
    return [w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP]


def name_words(name):
    return [w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", name)]


def restates(text, next_code):
    m = DECL.search(next_code or "")
    if not m:
        return False
    said = words(text)
    if not said or len(said) > 6:
        return False
    named = set(name_words(m.group(2)))
    return sum(1 for w in said if w in named or w.rstrip("s") in named) / len(said) >= 0.6


def load_areas(root):
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        import adr_lookup
        index = adr_lookup.find_index(root, None)
        if index:
            return adr_lookup.parse_areas(index.read_text(encoding="utf-8"))
    except Exception:
        pass
    return []


def area_of(areas, rel):
    for area in areas:
        if any(r.match(rel) for r in area["regex"]) and not area["globs"][0].startswith("**"):
            return area["name"]
    parts = rel.split("/")
    return "/".join(parts[:2]) if len(parts) > 2 else parts[0]


def scan_file(rel, path, syntax, idents=None):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (UnicodeDecodeError, OSError):
        return []
    blocks, current, state, first_block = [], None, {}, True

    def close():
        nonlocal current, first_block
        if current:
            blocks.append(current)
            first_block = False
        current = None

    for number, line in enumerate(lines, start=1):
        code, comment, col = code_and_comment(line, syntax, state)
        if idents is not None and code:
            idents.update(IDENT.findall(code))
        if comment is None:
            close()
            continue
        body = strip_marks(comment)
        if number == 1 and line.startswith("#!"):
            continue
        if SKIP_LINE.match(body):
            close()
            continue
        if code.strip():
            close()
            blocks.append({"start": number, "end": number, "kind": "trailing", "col": col,
                           "lines": [line], "texts": [body]})
            first_block = False
            continue
        doc = comment.lstrip().startswith(("///", "/**", "*", "#'")) or (current and current["kind"] == "doc")
        kind = "doc" if doc and syntax == "c" else "line"
        if current and current["end"] == number - 1 and current["kind"] in (kind, "doc", "line"):
            current["end"] = number
            current["lines"].append(line)
            current["texts"].append(body)
        else:
            close()
            current = {"start": number, "end": number, "kind": kind, "col": col, "lines": [line],
                       "texts": [body], "first": first_block}
    close()
    out = []
    for block in blocks:
        text = " ".join(t for t in block["texts"] if t).strip()
        if not text:
            continue
        nxt = lines[block["end"]] if block["end"] < len(lines) else ""
        tags = []
        if block.get("first") and block["start"] <= 3 and LICENSE.search(text):
            tags.append("license")
        if TODO.match(text):
            tags.append("todo")
        if EXCUSE.search(text):
            tags.append("excuse?")
        for name, rx in SIGNALS.items():
            if rx.search(text):
                tags.append(name)
        if block["kind"] == "doc" and restates(text, nxt):
            tags.append("restates")
        out.append({"file": rel, "start": block["start"], "end": block["end"], "kind": block["kind"],
                    "col": block["col"], "text": text, "tags": tags,
                    "sha": hashlib.sha1("\n".join(block["lines"]).encode()).hexdigest()[:12]})
    return out


def cmd_scan(args):
    root = project_root(args.root)
    out_dir = root / (args.out or ".decision-atlas")
    out_dir.mkdir(parents=True, exist_ok=True)
    areas = load_areas(root)
    records, files, idents = [], 0, set()
    for rel, path in sorted(list_files(root)):
        found = scan_file(rel, path, syntax_for(path), idents)
        files += 1
        for r in found:
            r["area"] = area_of(areas, rel)
            records.append(r)
    for r in records:
        names = {a or b for a, b in NAMED.findall(r["text"])}
        gone = sorted(n for n in names if n.split(".")[-1] not in idents)
        if gone:
            r["tags"].append("stale?")
            r["missing"] = gone
    for i, r in enumerate(records, start=1):
        r["id"] = f"c{i:05d}"
    with open(out_dir / "comments.jsonl", "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def bucket(r):
        if "license" in r["tags"]:
            return "license"
        if "todo" in r["tags"]:
            return "todo"
        if "excuse?" in r["tags"]:
            return "excuse?"
        if "stale?" in r["tags"]:
            return "stale?"
        if "restates" in r["tags"]:
            return "restates"
        if any(t in r["tags"] for t in ("rule", "who", "ref", "date")):
            return "decision?"
        return "explains?"

    by_area = {}
    for r in records:
        a = by_area.setdefault(r["area"], {"blocks": 0, "lines": 0, "decision?": 0, "explains?": 0,
                                           "restates": 0, "stale?": 0, "excuse?": 0, "todo": 0, "license": 0,
                                           "trailing": 0})
        a["blocks"] += 1
        a["lines"] += r["end"] - r["start"] + 1
        a[bucket(r)] += 1
        a["trailing"] += r["kind"] == "trailing"
    cols = ["blocks", "lines", "decision?", "explains?", "restates", "stale?", "excuse?", "todo", "license",
            "trailing"]
    own = sum(r["end"] - r["start"] + 1 for r in records if r["kind"] != "trailing" and "license" not in r["tags"])
    md = ["# Comment scan", "", f"{files} files, {len(records)} comment blocks, "
          f"{sum(a['lines'] for a in by_area.values())} lines. Deleting every comment but the licence headers "
          f"sheds about {own} lines (trailing comments shorten a line instead). The buckets are a first guess "
          "from keywords (stale? = names code that no longer exists); Claude sorts every block.", "",
          "| Area | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for name, a in sorted(by_area.items(), key=lambda kv: -kv[1]["blocks"]):
        md.append(f"| {name} | " + " | ".join(str(a[c]) for c in cols) + " |")
    (out_dir / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nWrote {out_dir}/comments.jsonl and summary.md")
    return 0


def load_records(out_dir):
    path = out_dir / "comments.jsonl"
    if not path.is_file():
        sys.exit(f"No {path}. Run `comment_scan.py scan` first.")
    return {r["id"]: r for r in (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l)}


def cmd_report(args):
    root, out_dir = out_dir_of(args)
    records = load_records(out_dir)
    plan = json.loads(Path(args.plan or out_dir / "plan.json").read_text(encoding="utf-8"))
    move, keep = set(plan.get("move", [])), set(plan.get("keep", []))
    gone = {k: set(plan.get(k, [])) for k in DELETE_KEYS}
    every = move | keep | set().union(*gone.values())
    unsorted = [i for i, r in records.items() if i not in every and "license" not in r["tags"]]
    shed = sum(records[i]["end"] - records[i]["start"] + 1 for i in every - keep
               if i in records and records[i]["kind"] != "trailing")
    md = ["# Proposal: every comment into ADRs", "",
          f"- **Moved into an area's ADR, then deleted:** {len(move)} comments",
          f"- **Deleted as tautology** (repeats the code): {len(gone['delete'])}",
          f"- **Deleted as stale** (no longer true): {len(gone['stale'])}",
          f"- **Deleted as excuse** (a hack; an issue asks for the fix): {len(gone['excuse'])}, "
          f"{len(plan.get('issues', []))} issues",
          f"- **Kept because a tool needs them:** {len(keep)}",
          f"- **Not sorted yet:** {len(unsorted)}",
          f"- **Lines shed:** about {shed}", "",
          "One ADR per area. New ADR files are marked new.", ""]
    if plan.get("questions"):
        md += ["## Questions for you", ""] + [f"- {q}" for q in plan["questions"]] + [""]
    if plan.get("issues"):
        md += ["## Issues to file (the hacks the excuses covered)", ""]
        for issue in plan["issues"]:
            where = ", ".join(f"`{records[c]['file']}:{records[c]['start']}`" for c in issue.get("from", [])
                              if c in records)
            md.append(f"- **{issue.get('title', '')}** {issue.get('fix', '')} ({where})")
        md.append("")
    md += ["## ADRs by area", ""]
    for adr in plan.get("adrs", []):
        label = "update" if (root / adr["file"]).is_file() else "new"
        md += [f"### {adr.get('area', '')} — `{adr['file']}` ({label}, {len(adr.get('from', []))} comments)", ""]
        md += [f"- {d}" for d in adr.get("decisions", [])]
        md += ["", "<details><summary>Source comments</summary>", ""]
        for cid in adr.get("from", []):
            r = records.get(cid)
            if r:
                md.append(f"- `{r['file']}:{r['start']}` {r['text'][:200]}")
        md += ["", "</details>", ""]
    for key, title in (("stale", "Stale comments"), ("delete", "Sample of tautologies")):
        md += [f"## {title}", ""]
        for cid in sorted(gone[key])[:40]:
            r = records.get(cid)
            if r:
                md.append(f"- `{r['file']}:{r['start']}` {r['text'][:160]}")
        md.append("")
    out = out_dir / "proposal.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {out}: move {len(move)}, tautology {len(gone['delete'])}, stale {len(gone['stale'])}, "
          f"excuse {len(gone['excuse'])}, issues {len(plan.get('issues', []))}, keep {len(keep)}, "
          f"unsorted {len(unsorted)}, lines shed ~{shed}, area ADRs with decisions {len(plan.get('adrs', []))}")
    return 0


def cmd_apply(args):
    root, out_dir = out_dir_of(args)
    records = load_records(out_dir)
    plan = json.loads(Path(args.plan or out_dir / "plan.json").read_text(encoding="utf-8"))
    ids = set(plan.get("move", [])).union(*(plan.get(k, []) for k in DELETE_KEYS))
    targets = [records[i] for i in ids if i in records]
    missing_adrs = [a["file"] for a in plan.get("adrs", []) if not (root / a["file"]).is_file()]
    if missing_adrs and not args.force:
        print("Write these ADR files first (the decisions must exist before their comments go):")
        for f in missing_adrs:
            print(f"  {f}")
        return 2
    by_file = {}
    for r in targets:
        by_file.setdefault(r["file"], []).append(r)
    removed, lines_removed, skipped = 0, 0, []
    for rel, items in sorted(by_file.items()):
        path = root / rel
        try:
            lines = path.read_text(encoding="utf-8").split("\n")
        except OSError:
            skipped += [(r, "file missing") for r in items]
            continue
        for r in sorted(items, key=lambda x: -x["start"]):
            chunk = lines[r["start"] - 1:r["end"]]
            if hashlib.sha1("\n".join(chunk).encode()).hexdigest()[:12] != r["sha"]:
                skipped.append((r, "changed since the scan"))
                continue
            if r["kind"] == "trailing":
                lines[r["start"] - 1] = lines[r["start"] - 1][:r["col"]].rstrip()
                lines_removed += 0
            else:
                del lines[r["start"] - 1:r["end"]]
                lines_removed += r["end"] - r["start"] + 1
                at = r["start"] - 1
                if 0 < at < len(lines) and lines[at - 1].strip() == "" and lines[at].strip() == "":
                    del lines[at]
            removed += 1
        path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Removed {removed} comments ({lines_removed} lines) in {len(by_file)} files.")
    for r, why in skipped:
        print(f"skipped {r['id']} {r['file']}:{r['start']}: {why}")
    return 1 if skipped else 0


FEATURE_PARENTS = {"features", "modules", "packages", "services", "apps", "pages", "screens", "domains",
                   "libs", "plugins", "routes", "views", "scenes", "flows"}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "root"


def out_dir_of(args):
    root = project_root(args.root)
    return root, root / (args.out or ".decision-atlas")


def load_area_file(out_dir):
    path = out_dir / "areas.json"
    if not path.is_file():
        sys.exit("No areas.json. Run `comment_scan.py areas` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def save_area_file(out_dir, areas):
    (out_dir / "areas.json").write_text(json.dumps(areas, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def existing_area_adrs(root):
    """Existing area ADRs, by the path in their title: `# 0007. Area: Checkout (`src/features/checkout`)`."""
    sys.path.insert(0, str(Path(__file__).parent))
    found = {}
    try:
        import adr_lookup
        index = adr_lookup.find_index(root, None)
    except Exception:
        index = None
    adr_dir = index.parent if index else root / "docs/adr"
    if not adr_dir.is_dir():
        return found
    for path in adr_dir.glob("*.md"):
        try:
            first = path.read_text(encoding="utf-8").splitlines()[0]
        except (OSError, IndexError):
            continue
        m = re.search(r"Area:.*\(`([^`]+)`\)", first)
        if m:
            found[m.group(1).rstrip("/")] = path.relative_to(root).as_posix()
    return found


def name_adrs(root, areas):
    """Give every area its ADR file: the existing one, or a unique NEW-area-<name>.md."""
    existing = existing_area_adrs(root)
    taken = {Path(a["adr"]).name for a in areas if a.get("adr")}
    for a in areas:
        if a.get("adr"):
            continue
        base = a["globs"][0].rstrip("*").rstrip("/") if a.get("globs") else ""
        if base in existing:
            a["adr"] = existing[base]
            continue
        parts = [p for p in re.split(r"[/ ]", a["name"].replace("(files at the top)", "top")) if p.strip("()")] or ["project"]
        first = 2 if parts[-1] == "top" and len(parts) > 1 else 1
        for size in range(first, len(parts) + 1):
            name = f"NEW-area-{slug('-'.join(parts[-size:]))}.md"
            if name not in taken:
                break
        taken.add(name)
        a["adr"] = f"docs/adr/{name}"
    return areas


def cmd_areas(args):
    root, out_dir = out_dir_of(args)
    records = load_records(out_dir).values()
    tree = {}
    for r in records:
        parts = r["file"].split("/")
        for depth in range(len(parts)):
            key = "/".join(parts[:depth])
            node = tree.setdefault(key, {"blocks": 0, "files": set(), "dirs": set(), "loose": 0, "loose_files": set()})
            node["blocks"] += 1
            node["files"].add(r["file"])
            if depth < len(parts) - 1:
                node["dirs"].add("/".join(parts[:depth + 1]))
            else:
                node["loose"] += 1
                node["loose_files"].add(r["file"])
    if not tree:
        sys.exit("No comments in comments.jsonl.")
    areas = [{"name": "Project", "globs": ["**"], "blocks": 0, "files": 0,
              "about": "Rules for the whole codebase, and files no narrower area covers"}]

    def visit(path, depth):
        node = tree[path]
        children = sorted(node["dirs"])
        while len(children) == 1 and node["loose"] == 0 and depth < 8:
            path, depth = children[0], depth + 1
            node = tree[path]
            children = sorted(node["dirs"])
        name = path.rsplit("/", 1)[-1].lower()
        if path and not (name in FEATURE_PARENTS or (node["blocks"] > args.split and len(children) >= 2 and depth < 6)):
            areas.append({"name": path, "globs": [f"{path}/**"], "blocks": node["blocks"], "files": len(node["files"])})
            return
        if node["loose"] and path:
            areas.append({"name": f"{path} (files at the top)", "globs": [f"{path}/*"], "blocks": node["loose"],
                          "files": len(node["loose_files"])})
        if not path:
            areas[0]["blocks"], areas[0]["files"] = node["loose"], len(node["loose_files"])
        for child in children:
            visit(child, depth + 1)

    visit("", 0)
    name_adrs(root, areas)
    save_area_file(out_dir, areas)
    md = ["# Proposed areas", "",
          f"{len(areas)} areas, one ADR each. A folder named like features, packages or services is split into its "
          f"children; a folder with more than {args.split} comment blocks is split too. **Project** (`**`) holds rules "
          "for the whole codebase. Add other wide areas the code needs (for example \"All UI\" over every UI "
          "folder), merge areas that are one thing and rename them to what people call them, in areas.json, then "
          "`split`.", "", "| Area | Paths | ADR | Comment blocks | Files |", "|---|---|---|---|---|"]
    for a in areas:
        md.append(f"| {a['name']} | `{'`, `'.join(a['globs'])}` | {a['adr']} | {a.get('blocks', '')} | {a.get('files', '')} |")
    (out_dir / "areas.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


def area_matchers(areas):
    sys.path.insert(0, str(Path(__file__).parent))
    import adr_lookup
    out = []
    for a in areas:
        for g in a["globs"]:
            out.append((len(g.replace("*", "")), adr_lookup.glob_to_regex(g), a))
    return sorted(out, key=lambda t: -t[0])


def most_specific(matchers, rel):
    for _, rx, area in matchers:
        if rx.match(rel):
            return area
    return None


def next_adr_number(root):
    numbers = [0]
    for folder in ("docs/adr", "doc/adr", "docs/decisions", "adr"):
        if (root / folder).is_dir():
            for path in (root / folder).glob("*.md"):
                m = re.match(r"^(\d{3,5})", path.name)
                if m:
                    numbers.append(int(m.group(1)))
    return max(numbers) + 1


def cmd_split(args):
    root, out_dir = out_dir_of(args)
    records = list(load_records(out_dir).values())
    areas = name_adrs(root, load_area_file(out_dir))
    save_area_file(out_dir, areas)
    matchers = area_matchers(areas)
    by_area = {a["name"]: [] for a in areas}
    for r in records:
        if "license" in r["tags"]:
            continue
        area = most_specific(matchers, r["file"])
        by_area[(area or areas[0])["name"]].append(r)
    batch_dir = out_dir / "batches"
    if batch_dir.exists():
        for old in batch_dir.glob("*"):
            old.unlink()
    batch_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "plans").mkdir(exist_ok=True)
    batches, small = [], []
    for a in areas:
        items = by_area[a["name"]]
        if not items:
            continue
        if len(items) < args.min:
            small.append((a, items))
            continue
        chunks = [items[i:i + args.max] for i in range(0, len(items), args.max)]
        for k, chunk in enumerate(chunks, start=1):
            batches.append(([a], chunk, slug(a["name"]) + (f"-part{k}" if len(chunks) > 1 else "")))
    group, group_items = [], []
    for a, items in small:
        group.append(a)
        group_items += items
        if len(group_items) >= args.min * 3:
            batches.append((group, group_items, "small-" + slug(group[0]["name"])))
            group, group_items = [], []
    if group:
        batches.append((group, group_items, "small-" + slug(group[0]["name"])))
    index = ["# Sorting batches", "",
             "One sorter per batch. It reads its batch file, `references/comment-sorting.md` and the area list below, "
             "and writes `plans/<batch>.json`. Every comment is moved (its knowledge becomes a line in one area's ADR: "
             "usually this batch's area, a wider area such as Project when the rule is wider) or deleted. Only a "
             "comment a tool needs is kept.", "",
             "| Batch | Area | ADR | Comments |", "|---|---|---|---|"]
    for n, (group, items, name) in enumerate(batches, start=1):
        bname = f"{n:02d}-{name}"
        with open(batch_dir / f"{bname}.jsonl", "w", encoding="utf-8") as f:
            for r in items:
                f.write(json.dumps({k: r[k] for k in ("id", "file", "start", "end", "kind", "text", "tags")},
                                   ensure_ascii=False) + "\n")
        index.append(f"| {bname} | {', '.join(a['name'] for a in group)} | {', '.join(a['adr'] for a in group)} | {len(items)} |")
    index += ["", "## All areas and their ADRs", "", "| Area | Paths | ADR |", "|---|---|---|"]
    index += [f"| {a['name']} | `{'`, `'.join(a['globs'])}` | {a['adr']} |" for a in areas]
    (batch_dir / "index.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    print("\n".join(index[:index.index("## All areas and their ADRs")]))
    return 0


def cmd_merge(args):
    root, out_dir = out_dir_of(args)
    records = load_records(out_dir)
    areas = load_area_file(out_dir)
    area_files = {a["adr"]: a for a in areas}
    plans = sorted((out_dir / "plans").glob("*.json"))
    if not plans:
        sys.exit("No plans in plans/. The sorters write one per batch.")
    merged = {"adrs": {}, "move": [], "delete": [], "stale": [], "excuse": [], "keep": [], "issues": [],
              "questions": []}
    seen, problems = {}, []
    for plan_path in plans:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        for key in ("move", "keep") + DELETE_KEYS:
            for cid in plan.get(key, []):
                if cid in seen and seen[cid] != key:
                    problems.append(f"{cid} is in {seen[cid]} and {key} ({plan_path.name})")
                seen[cid] = key
                merged[key].append(cid)
        merged["questions"] += plan.get("questions", [])
        merged["issues"] += plan.get("issues", [])
        for adr in plan.get("adrs", []):
            if adr["file"] not in area_files:
                problems.append(f"{plan_path.name}: {adr['file']} is not an area's ADR (one ADR per area; add the area "
                                "to areas.json or use an existing one)")
                continue
            entry = merged["adrs"].setdefault(adr["file"], {"file": adr["file"], "area": area_files[adr["file"]]["name"],
                                                             "decisions": [], "from": []})
            entry["decisions"] += [d for d in adr.get("decisions", []) if d not in entry["decisions"]]
            entry["from"] += [c for c in adr.get("from", []) if c not in entry["from"]]
    moved_into = {c for a in merged["adrs"].values() for c in a["from"]}
    for cid in set(merged["move"]) - moved_into:
        problems.append(f"{cid} is moved but no ADR lists it in `from`")
    filed = {c for i in merged["issues"] for c in i.get("from", [])}
    for cid in set(merged["excuse"]) - filed:
        problems.append(f"{cid} is an excuse but no issue lists it in `from`")
    number = next_adr_number(root)
    for a in areas:
        if "/NEW-" in a["adr"]:
            new = a["adr"].replace("NEW-", f"{number:04d}-")
            number += 1
            if a["adr"] in merged["adrs"]:
                merged["adrs"][new] = {**merged["adrs"].pop(a["adr"]), "file": new}
            a["adr"] = new
    save_area_file(out_dir, areas)
    for key in ("move", "keep") + DELETE_KEYS:
        merged[key] = sorted(set(merged[key]))
    order = {a["adr"]: i for i, a in enumerate(areas)}
    merged["adrs"] = sorted(merged["adrs"].values(), key=lambda a: order.get(a["file"], 999))
    unsorted = [cid for cid, r in records.items() if cid not in seen and "license" not in r["tags"]]
    (out_dir / "plan.json").write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Merged {len(plans)} plans: move {len(merged['move'])}, tautology {len(merged['delete'])}, stale "
          f"{len(merged['stale'])}, excuse {len(merged['excuse'])} ({len(merged['issues'])} issues), keep "
          f"{len(merged['keep'])} (tool comments), {len(areas)} area ADRs numbered, questions "
          f"{len(merged['questions'])}, not sorted {len(unsorted)}.")
    for p in problems:
        print("problem:", p)
    return 1 if problems or unsorted else 0


def cmd_table(args):
    root, out_dir = out_dir_of(args)
    areas = load_area_file(out_dir)
    number = lambda f: (re.match(r"(\d{3,5})", Path(f).name) or [None, "NEW"])[1]
    print("| Area | Paths | ADR | Note |\n|---|---|---|---|")
    for a in areas:
        print(f"| {a['name']} | `{'`, `'.join(a['globs'])}` | {number(a['adr'])} | |")
    return 0


def count_comments(root, only=None):
    counts, where = {}, {}
    for rel, path in list_files(root):
        if only and not any(rel == o or rel.startswith(o.rstrip("/") + "/") or fnmatch.fnmatch(rel, o)
                            for o in only):
            continue
        found = [r for r in scan_file(rel, path, syntax_for(path)) if "license" not in r["tags"]]
        if found:
            counts[rel] = len(found)
            where[rel] = found
    return counts, where


def cmd_ratchet(args):
    root = project_root(args.root)
    path = root / (args.baseline or BASELINE)
    counts, where = count_comments(root, args.paths)
    if args.init:
        path.write_text(json.dumps(dict(sorted(counts.items())), indent=1) + "\n", encoding="utf-8")
        print(f"Wrote {path.name}: {sum(counts.values())} comment blocks in {len(counts)} files. Commit it.")
        return 0
    if not path.is_file():
        sys.exit(f"No {path.name}. Run `comment_scan.py ratchet --init` once and commit it.")
    base = json.loads(path.read_text(encoding="utf-8"))
    grew = [(rel, n, base.get(rel, 0)) for rel, n in sorted(counts.items()) if n > base.get(rel, 0)]
    for rel, n, allowed in grew:
        print(f"{rel}: {n} comments, baseline {allowed}. No new comments: put what it says in the area's ADR.")
        for r in where[rel][:5]:
            print(f"  {rel}:{r['start']}  {r['text'][:100]}")
    in_scope = lambda rel: not args.paths or any(rel == o or rel.startswith(o.rstrip("/") + "/")
                                                 or fnmatch.fnmatch(rel, o) for o in args.paths)
    lowered = {rel: counts.get(rel, 0) for rel, allowed in base.items()
               if in_scope(rel) and counts.get(rel, 0) < allowed}
    if lowered and not args.check:
        for rel, n in lowered.items():
            if n:
                base[rel] = n
            else:
                base.pop(rel)
        path.write_text(json.dumps(dict(sorted(base.items())), indent=1) + "\n", encoding="utf-8")
        print(f"Lowered the baseline for {len(lowered)} files; commit {path.name}.")
    total = sum(base.values())
    if grew:
        print(f"Ratchet failed: {len(grew)} files gained comments.")
        return 1
    print(f"Ratchet ok: {total} comment blocks left in the baseline.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("scan", "areas", "split", "merge", "report", "apply", "table", "ratchet"):
        p = sub.add_parser(name)
        if name in ("report", "apply", "table"):
            p.add_argument("plan", nargs="?")
        p.add_argument("--root")
        p.add_argument("--out")
        if name == "areas":
            p.add_argument("--split", type=int, default=300, help="split a folder with more comment blocks than this")
        if name == "split":
            p.add_argument("--min", type=int, default=40, help="group areas with fewer comments into shared batches")
            p.add_argument("--max", type=int, default=400, help="split an area with more comments into parts")
        if name == "apply":
            p.add_argument("--force", action="store_true", help="delete even if an ADR file is missing")
        if name == "ratchet":
            p.add_argument("paths", nargs="*", help="check only these files, folders or globs (pre-commit)")
            p.add_argument("--init", action="store_true", help="write the baseline from today's counts")
            p.add_argument("--check", action="store_true", help="never write the baseline (CI)")
            p.add_argument("--baseline", help=f"baseline file (default {BASELINE} at the root; commit it)")
    args = parser.parse_args()
    commands = {"scan": cmd_scan, "areas": cmd_areas, "split": cmd_split, "merge": cmd_merge,
                "report": cmd_report, "apply": cmd_apply, "table": cmd_table, "ratchet": cmd_ratchet}
    return commands[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
