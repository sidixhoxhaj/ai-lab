---
name: decision-atlas
description: Move everything written in code comments into architecture decision records (ADRs), one ADR per area of the code, and keep code free of comments from then on. Scans every comment in the repo, proposes the areas (path sets, one ADR each) for the user to accept, splits the comments into one batch per area, sorts each batch (knowledge -> a line in an area's ADR, noise -> deleted), proposes the result, and after the user accepts writes the ADRs, deletes the comments, builds the "By area" index, adds hooks so Claude reads a file's ADRs before every edit, writes the no-comments rule into CLAUDE.md or AGENTS.md, and adds a ratchet lint so the comment count can only fall. Stale comments are deleted, comments that excuse a hack are deleted and filed as issues. Use to set this up in a repo, before editing code in a repo that has the index, or when a change might go against an earlier decision. Any codebase and language: apps, web, back ends, libraries, infrastructure, monorepos.
type: skill
category: Software Development
---

# decision-atlas

**Code has no comments. What a comment would say goes into the ADR of the area the code belongs to.** Every area of the code (a set of paths) has exactly one ADR. Before every edit a hook gives Claude the ADRs of the file's areas, so the knowledge is always in front of it without living in the code, where it drifts.

```
docs/adr/
  README.md               the ADR list and the "By area" table: area -> paths -> its one ADR
  0001-area-project.md    Project (`**`): rules for the whole codebase
  0002-area-ui.md         a wide area, e.g. All UI (every UI folder)
  0007-area-checkout.md   a narrow area, e.g. src/features/checkout
```

- **One area, one ADR.** An area is a set of paths. Narrow areas follow the code's layout (a feature, package, service, `infra/`). Wide areas hold rules that span them: **Project** (`**`) always, plus any others the code needs (All UI, Public API, Database, Infrastructure). A file sits in its narrow area and every wide area that covers it, and the hook shows all of their ADRs.
- **An area ADR is kept up to date**: what the area is, then its decisions and knowledge as short lines, each with its date and who decided when known. A replaced line is struck through with what replaced it. Format: `references/area-adr.md`.
- **Older one-decision ADRs** are folded into the area ADR whose paths they govern: the area ADR links them, and the old file's status becomes `folded into NNNN` (it stays as history, never deleted).
- **Comments that stay** are only those a tool reads: licence headers, lint and compiler directives, generated-file markers. Nothing else.

Files: `scripts/comment_scan.py` (scan, areas, split, merge, report, apply, table, ratchet), `scripts/adr_lookup.py` (lookup, check, hook, reset), `references/comment-sorting.md`, `references/area-adr.md`, `references/index-format.md`, `references/hook.md`. Python 3, standard library only. `S` below means `python3 <skill>/scripts/comment_scan.py`; its working files go to `.decision-atlas/` (git-ignore it).

## Setup: the standard run

Two approvals: the areas (phase 2), then the result (phase 6). Nothing is deleted before the second.

**All at once or area by area.** A small repo goes in one run. On a large one, run phases 3 to 8 for one area or a few at a time (each its own commit or PR), with the ratchet (phase 7) in place from the first one: the comments not yet harvested stay, but no file can gain one.

0. **Discover.** Find the ADR folder (`docs/adr/`, `doc/adr/`, `docs/decisions/`, `adr/`; none: create `docs/adr/` with a README), the agent guide (`CLAUDE.md`, `AGENTS.md`), the agent definitions, the build and test commands. Read every existing ADR's title, status and decision. Check `git status`; ask the user to commit or stash unrelated changes so the harvest is one reviewable diff.
1. **Scan.** `S scan`: every comment block (id, file, lines, kind, text, keyword tags, hash) in `comments.jsonl`, counts in `summary.md`, with a first guess per area (decision?, explains?, restates, stale?, excuse?, todo) and the lines that deleting every comment would shed. Tell the user that number.
2. **Areas = ADRs.** `S areas` proposes the areas from the layout, each with its ADR file: Project (`**`), one per feature, package or service (a folder named like features, packages or services splits into its children; a folder over 300 comment blocks splits too, `--split N`), with existing area ADRs matched by the path in their title. Then make it fit how the team talks about the code: add the wide areas the code needs (All UI, Public API, Database, Infrastructure), merge areas that are one thing, rename them, decide whether tests get their own areas or belong to what they test. Map each existing one-decision ADR to the area that will take it in. Edit `areas.json`. **Ask the user** to accept, as choices: accept (Recommended) / change (say which). Show the table: area, paths, ADR file, comment count.
3. **Split.** `S split` puts each comment in the batch of its most specific area: small areas share a batch, large ones split into parts of 400. `batches/index.md` lists the batches and every area with its ADR file.
4. **Sort, one batch per worker.** Each sorter (a subagent per batch on a big repo, one or a few at a time; on a small repo, you in turn) gets its batch file, `references/comment-sorting.md`, `references/area-adr.md`, `batches/index.md`, and the existing ADRs of its areas. It reads every comment against the code it sits on, and writes `plans/<batch>.json` with each comment in one list: **stale** (no longer true: deleted), **excuse** (covers a hack: deleted, with an issue that names the fix), **move** (a decision record: its knowledge becomes a line in one area's ADR, usually its own area, a wider one when the rule is wider), **delete** (a tautology or noise), **keep** (only if a tool needs it), and questions for the user. It returns a two-line summary only.
5. **Merge.** `S merge` combines the plans into `plan.json`, refuses any ADR that is not an area's ADR, lists comments sorted twice, moved without an ADR or not sorted, and numbers every new area ADR after the highest existing number. Fix and merge again until it is clean. Join duplicate lines from different sorters.
6. **Propose and ask.** `S report` writes `proposal.md`: the counts per category and the lines shed, the questions, the issues to file, per area ADR its lines with the source comments, the stale comments, and a sample of tautologies. Give it to the user (publish it as a page if the host can) and say plainly: how many comments move, how many are deleted as tautology, stale and excuse, how many issues get filed, which ADR files are new, and about how many lines go. Ask, as choices: accept all (Recommended) / accept area by area / change first.
7. **Apply.**
   - Write every area ADR (`references/area-adr.md`), including areas with no lines yet (what the area is, and its links). Fold the old one-decision ADRs in. Update the README list.
   - File the issues in the project's tracker (`gh issue create` on GitHub, otherwise the backlog or roadmap file the project uses; ask which if there are several), one per hack, naming the file and the fix.
   - `S apply` deletes every moved, tautology, stale and excuse comment. It refuses while an area ADR in the plan is missing, and skips a comment that changed since the scan (re-scan and sort those).
   - `S table` prints the By-area rows; put them in the README (`references/index-format.md`) and run `adr_lookup.py --check` until it reports nothing.
   - Add both hooks (`references/hook.md`): the lookup before each edit, the reset after the context is summarised. Without comments, the hook is how Claude sees the knowledge, so it is required.
   - **The lint rule, as a ratchet.** `S ratchet --init` writes `.comment-baseline.json` (comment blocks per file, licence headers and tool directives not counted) at the root; commit it. Wire `S ratchet` into the project's check (CI, the verify or lint script, a pre-commit hook with the staged files as arguments; `--check` in CI so it never rewrites the file). It fails when a file has more comments than its baseline, or a new file has any, and lowers the baseline as comments go. The goal is an empty baseline; then the ratchet is a plain no-comments lint. Where the language has a native rule that bans comments, it may replace the ratchet once the baseline is empty (references/hook.md).
   - Write the rule into the agent guide (below), and into every agent definition that edits code. Remove or rewrite any instruction that asks for comments (style guides, ADRs, skills that say "explain it in a comment" or "doc comment says why"): it now says "in the area's ADR". Add the same rule to `CONTRIBUTING.md` for people who edit without Claude.
8. **Verify.** Build and test: deleting comments must change no behaviour, so a failure is a deleted comment a tool needed; restore it from git and add it to keep. `S ratchet` passes and the baseline went down. `git diff --stat`. Report: areas, comments moved, deleted (tautology, stale, excuse) and kept, lines shed, issues filed, ADR files written, questions answered, comments left in the baseline, `--check` result, what was not verified.

### The rule for the agent guide

Write it in the guide's house style, near the top, with the project's real paths:

> **No comments in code.** Do not write comments, doc comments or commented-out code in any file. What a comment would say (what something is, why it is that way, a rule, a decision, a workaround, a number's meaning) goes as a short line into the ADR of the area the file belongs to (`docs/adr/README.md`, By area). The only comments allowed are those a tool reads: licence headers, lint and compiler directives, generated-file markers.
>
> **Read before you change.** Before changing a file, read the ADRs of its areas; a hook adds them before each edit. A change that goes against one stops for the user. A new decision, the user's too, is added to the area's ADR with its date and who decided, before the task ends.

## Before a change (every time)

1. **Look up.** The hook adds the ADRs of the file's areas once per area per session, and again after the context is summarised. Without it, run `adr_lookup.py <files>`.
2. **Read** them: the narrow area's ADR and every wide one that covers the file.
3. **Say it in one line**, for example `ADRs: 0007 Checkout, 0002 All UI, 0001 Project. No conflict.` Put the same line and paths in any brief for a subagent.
4. **Conflict?** Stop and ask, as a choice: follow the ADR (Recommended) / change the plan / change the decision (strike the old line, add the new one with the date).

## After a change

- **Write no comments.** Anything worth saying goes into the area's ADR as a line, with the date and who decided when it is a decision. The ratchet fails the build on a new one.
- **No excuses either.** If a change needs a hack, say so to the user and file an issue for the proper fix; do not justify it in the code or in an ADR.
- **A rule wider than the area** goes into the widest area it applies to (All UI, Project).
- **A new folder** joins an area or becomes one (with its ADR); update the table and run `adr_lookup.py --check`.

## Rules

- One area, one ADR; one line per piece of knowledge, said once, in the widest area it applies to.
- Read only the ADRs of the files' areas, not all of them.
- Delete only what the user accepted, only through `apply`, and only after the ADRs that take the knowledge exist and the issues are filed.
- Never move a stale or excusing comment into an ADR; an ADR holds only what is true and chosen.
- No private data (team ids, local paths, people's contact details) in ADRs or the index.
