---
name: screens-map
description: Build a clickable screen map of an app - a screenshot of every screen, laid out as a flow (which screen opens which), in light and dark and on several OS versions, with a "built from" view of the components each screen uses. Use when the user wants to map or screenshot every screen of an app, see the screen flow or sitemap of an app, do visual QA of all views in light/dark and across OS versions, or see which components are used where. Works for iOS, Android, web, Flutter and React Native.
type: skill
category: Mobile Development
---

# screens-map

Turns an app into `screens-map/index.html`: one lane per area, a card per screen, arrows for "opens", a tooltip with all screenshots plus a layout skeleton, and a component filter. It starts from zero in any app project.

Output in the target project (only these two files at the top; everything else under `assets/`):

```
screens-map/
  index.html
  views.json          hand-kept: screen id -> view/component name
  assets/
    map.js  map.css  theme.css  screens.js  ui.js
    shots/<variant>/<screen-id>.png   (identical shots stored once in shots/shared/; a variant is device x OS x appearance)
```

Read `references/workflow.md` first for the principles, `references/platforms.md` for the target platform, `references/data-formats.md` for schemas, `references/page-spec.md` only if you change the page. Scripts are in `scripts/`, the page in `templates/`, a worked example at the end of `references/data-formats.md`.

## Workflow

Do the phases in order. Do not build the map (phase 4) before the user has answered the phase 3 questions. The map is not done until phase 7 has put it in the project's docs.

0. **Discover.** Inspect the project and list: app name and logo, platforms, UI framework, existing UI-test target and framework, how to launch with seeded/demo data and a fixed clock, accessibility identifiers (or test tags) coverage, OS versions to cover (newest + minimum supported), appearances, device(s) and their poses, which orientations the app supports on each device (read from the project before any run, see `references/platforms.md`, Orientations), the app's areas/tabs, available simulators/emulators, memory limits (run one simulator/emulator at a time), and the app's palette (accent, background, cards, text, light and dark; where to look per platform is in `references/workflow.md`). Report it in a few lines, then ask the **setup questions** (below) before building anything.
1. **Build the capture tool.** One test per area, fresh launch each, stable ids, skip-with-a-log-line instead of failing, numbered shots `NN-name.png`, a `manifest.jsonl` of "screen B was opened from screen A via control X" kept with a STACK of open screens. Cover every area's states, not only the filled happy path: go through the states checklist in `references/workflow.md` and seed or relaunch for each (a state reached by a relaunch is recorded as `stateOf` its base screen). A runner script loops variants (device x pose x OS x appearance), one simulator or emulator at a time. Put it next to the project's own test/tool conventions. The core logic is in `references/workflow.md`, Phase 1.
2. **Run and check.** Run it, count shots and skips, re-run only failed test methods. Every saved PNG needs a manifest line. Known harness issues are in `references/workflow.md`.
3. **Ask the user** only what neither the project nor the start prompt settles (see `references/workflow.md`): states the tour could not reach, real ambiguities, whether to commit the screenshots. Take everything else from the project without asking for confirmation: app name and logo, colours, variant labels, areas and their order, screen names, component tiers, wrappers and frames. List those choices in the summary so the user can correct them. Wait for answers; with nothing open, go on.
4. **Build the data.** Write `screens-map.config.json` from the answers (see `references/data-formats.md`), then run `scripts/screens_map.py --init` (shots, manifest, views.json, `assets/screens.js`), fill `views.json` by hand from the code, then run `scripts/ui_scan.py` (`assets/ui.js`). Act on every warning both scripts print (shared lane colours, shots without a manifest line, screens falling to the default frame, views.json names not found, components no screen uses, scroll pages that did not line up) or tell the user why it stays.
5. **The page.** `--init` copied `templates/index.html`, `map.js`, `map.css`. Nothing app-specific is hard-coded in them: name, logo, areas, variants, tiers and wrappers come from `screens.js` and `ui.js`, and every colour from `assets/theme.css`, generated from the config's `theme` block. Do not edit the templates unless the user asks for a behaviour change; if so, follow `references/page-spec.md`.
6. **Verify.** Headless-Chrome screenshots and a click/key test (see `references/workflow.md`, Phase 6). Report counts: screens, shots, skips, screens without a view (`?`), screens with missing shots (red dot).
7. **Document it in the project.** Add how to run the tour and rebuild the map to the project's own docs, where its other commands are (agent guide such as `AGENTS.md` / `CLAUDE.md`, README, a tools doc). If the project has a docs agent or skill, run it. See `references/workflow.md`, Phase 7.

## Asking the user

Every question is a choice the user can select, never a field to fill in. Use the question tool when there is one (for example AskUserQuestion: up to 4 questions per call, 2-4 options each, multi-select where several apply, the recommended option first and marked "(Recommended)"); otherwise a short numbered list of options. Build the options from what phase 0 found (the simulators that exist, the OS versions the project supports), so the user can answer with one click. The user can always type something else.

**Setup questions** (after phase 0, one call):
1. OS versions: newest + minimum supported (Recommended) / newest only / minimum only. Name the versions found.
2. Appearances: light and dark (Recommended) / light only / dark only.
3. Devices (multi-select): the form factors the project builds for (phone, tablet, watch, TV, desktop, car, headset; see `references/platforms.md`, Devices), each with the installed simulator or emulator that fits; the main one first and recommended. One size per form factor unless the user asks for more.
4. Poses, for a device with several (multi-select): the postures and orientations the app supports (`references/platforms.md`, Poses), for a foldable closed and open only, recommended; half-open postures only if asked.
5. Screenshots in git: git-ignore them (Recommended, say the expected size) / commit them.
Ask about states, demo data or areas here only if phase 0 left them open (for example no way to seed data: add a seed launch argument (Recommended) / tour with an empty app).

**After the run** (phase 3), the same way: one question per open point, options from what was found.

Rules: Python 3 standard library only (Pillow is optional: with it the builder stitches scroll pages into full-length shots); never commit private data (signing ids, local paths) into the config; one simulator or emulator at a time; the capture test must assert nothing and must be skipped in normal test runs unless its output-dir variable is set.
