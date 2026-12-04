---
name: screens-map
description: Build a clickable screen map of an app - a screenshot of every screen, laid out as a flow (which screen opens which), in light and dark and on several OS versions, with a "built from" view of the components each screen uses. Use when the user wants to map or screenshot every screen of an app, see the screen flow or sitemap of an app, do visual QA of all views in light/dark and across OS versions, or see which components are used where. Works for iOS, Android, web, Flutter and React Native.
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
    shots/<variant>/<screen-id>.png   (identical shots stored once in shots/shared/)
```

Read `references/workflow.md` first for the principles, `references/platforms.md` for the target platform, `references/data-formats.md` for schemas, `references/page-spec.md` only if you change the page. Scripts are in `scripts/`, the page in `templates/`, a worked example at the end of `references/data-formats.md`.

## Workflow

Do the phases in order. Do not build the map (phase 4) before the user has answered the phase 3 questions.

0. **Discover.** Inspect the project and list: platforms, UI framework, existing UI-test target and framework, how to launch with seeded/demo data and a fixed clock, accessibility identifiers (or test tags) coverage, OS versions to cover (newest + minimum supported), appearances, device(s), the app's areas/tabs, available simulators/emulators, memory limits (run one simulator/emulator at a time), and the app's palette (accent, background, cards, text, light and dark; where to look per platform is in `references/workflow.md`). Report it in a few lines.
1. **Build the capture tool.** One test per area, fresh launch each, stable ids, skip-with-a-log-line instead of failing, numbered shots `NN-name.png`, a `manifest.jsonl` of "screen B was opened from screen A via control X" kept with a STACK of open screens. A runner script loops variants (OS x appearance), one device at a time. Put it next to the project's own test/tool conventions. The core logic is in `references/workflow.md`, Phase 1.
2. **Run and check.** Run it, count shots and skips, re-run only failed test methods. Known harness issues are in `references/workflow.md`.
3. **Ask the user** everything the code cannot decide (checklist in `references/workflow.md`): area grouping and order, screen names, which screens are the same view, variant labels, brand name/logo, the colours (confirm the palette you found), component tier naming, what counts as a wrapper. Ask only what you cannot resolve from the code. Wait for answers.
4. **Build the data.** Write `screens-map.config.json` from the answers (see `references/data-formats.md`), then run `scripts/screens_map.py --init` (shots, manifest, views.json, `assets/screens.js`) and `scripts/ui_scan.py` (`assets/ui.js`). Fill `views.json` by hand from the code.
5. **The page.** `--init` copied `templates/index.html`, `map.js`, `map.css`. Nothing app-specific is hard-coded in them: name, logo, areas, variants, tiers and wrappers come from `screens.js` and `ui.js`, and every colour from `assets/theme.css`, generated from the config's `theme` block. Do not edit the templates unless the user asks for a behaviour change; if so, follow `references/page-spec.md`.
6. **Verify.** Headless-Chrome screenshots and a click/key test (see `references/workflow.md`, Phase 6). Report counts: screens, shots, skips, screens without a view (`?`), screens with missing shots (red dot).

Rules: Python 3 standard library only; never commit private data (signing ids, local paths) into the config; one simulator or emulator at a time; the capture test must assert nothing and must be skipped in normal test runs unless its output-dir variable is set.
