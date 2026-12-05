# decision-atlas

A Claude Code skill for any codebase (apps, web, back ends, libraries, monorepos) that takes everything written in code comments, moves it into architecture decision records (ADRs), one ADR per area of the code, and keeps the code free of comments from then on.

**The rule it sets up: no comments in code.** What a comment would say goes as a short line into the ADR of the area the file belongs to. A hook gives Claude a file's ADRs before every edit, so the knowledge is always in front of it, in one place, instead of scattered through the code where it drifts.

## What it does

1. **Scans every comment** in the repo (Swift, Kotlin, Java, JS/TS, Go, C/C++, C#, Dart, Rust, Python, Ruby, shell, YAML, SQL and more), skipping strings, licence headers and tool directives.
2. **Proposes the areas, one ADR each**: a Project area for the whole codebase, one per feature, package or service from the layout, and wide areas such as All UI or Public API. Existing ADRs are matched or folded in. You accept or change them.
3. **Splits the comments by area**: one batch per area, each sorted on its own (by a subagent on a big repo) into four kinds:
   - **Decision record**: knowledge the code can't show. It becomes a line in the right area's ADR.
   - **Tautology**: repeats the code. Deleted.
   - **Stale**: no longer true (names code that's gone, describes old behaviour). Deleted, never moved.
   - **Excuse**: covers for a hack ("for now", "workaround", "FIXME"). Deleted, and an issue is filed to fix the hack.
4. **Proposes the result**: the counts and the lines it will shed, every area ADR with its lines and the comments they came from, the issues to file, questions where comments disagree, and the deletions.
5. **After you accept**: writes the ADRs, files the issues, deletes the comments (only those unchanged since the scan), builds the "By area" table, adds the hooks and the ratchet lint, writes the no-comments rule into `CLAUDE.md` or `AGENTS.md` and the agent definitions, and runs the build and tests.
6. **From then on**: Claude reads a file's ADRs before changing it, stops and asks when a change goes against one, writes no comments, and adds new decisions (yours too) to the area's ADR. The ratchet fails the build when any file gains a comment, for people too, and its baseline only goes down, so a big repo can be harvested one area at a time.

## Install

Copy this folder to `<project>/.claude/skills/decision-atlas/` (the hooks point there, so the team gets them too) or `~/.claude/skills/decision-atlas/` (all your projects).

## Start prompt

Commit or stash your work first, then paste this into Claude Code at the root of the project. There is nothing to fill in.

```text
Use the decision-atlas skill on this repo: every comment moves into ADRs, one ADR per area of the code,
and from now on the code has no comments.

1. Scan every comment in the repo and show me the counts, and how many lines deleting them would shed.
2. Propose the areas, one ADR each (a Project area, the features, packages or services, and any wide
   areas the code needs), with their paths and how many comments each has. Fold existing ADRs in.
   Wait for me to accept them.
3. Split the comments into one batch per area and sort each batch with its own subagent, a few at a
   time, checking each comment against its code:
   - decision record: becomes a line in the right area's ADR
   - tautology (repeats the code): deleted
   - stale (no longer true): deleted, never moved
   - excuse (covers a hack): deleted, with an issue to fix the hack
   Only comments a tool needs stay.
4. Merge the batches and show me the proposal: every area ADR with its lines and source comments,
   the issues to file, questions where comments disagree, what gets deleted, and the lines shed.
   Delete nothing until I accept.
5. Then write the ADRs, file the issues, delete the comments, build the By area table, add the hooks,
   add the comment ratchet (baseline committed, wired into our checks and CI), put the no-comments rule
   in CLAUDE.md or AGENTS.md and in every agent that edits code, remove any instruction that asks for
   comments, and run the build and tests.
   If the repo is large, propose doing it area by area, one commit each, with the ratchet in place from
   the first.

Ask me only what the repo can't tell you, as choices I can select. At the end, tell me what changed and
what was not verified.
```

## The scripts

```sh
python3 scripts/comment_scan.py scan     # every comment -> .decision-atlas/comments.jsonl + summary.md
python3 scripts/comment_scan.py areas    # proposed areas, one ADR each -> areas.json + areas.md
python3 scripts/comment_scan.py split    # one batch of comments per area -> batches/
python3 scripts/comment_scan.py merge    # the sorters' plans/*.json -> plan.json, new ADRs numbered
python3 scripts/comment_scan.py report   # plan.json -> proposal.md
python3 scripts/comment_scan.py apply    # delete the accepted comments
python3 scripts/comment_scan.py table    # By area rows from areas.json
python3 scripts/comment_scan.py ratchet [--init|--check] [files]   # the lint: no file gains a comment
python3 scripts/adr_lookup.py path/to/file.ext     # the ADRs for a file
python3 scripts/adr_lookup.py --check              # gaps in the By area table
python3 scripts/adr_lookup.py --hook | --reset     # Claude Code hooks (stdin)
```

Python 3, standard library only.

## Layout

`SKILL.md` workflow, `references/` (comment-sorting, area-adr, index-format, hook), `scripts/` (`comment_scan.py`, `adr_lookup.py`).

## Licence

MIT. See [LICENSE](../../LICENSE) at the root of this repository.
