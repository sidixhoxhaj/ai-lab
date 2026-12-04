# Workflow and principles

## Phase 0: Discover (what to check in the project)
Read the repo; do not ask what you can find. Write down:
- Platform(s) and UI framework (SwiftUI/UIKit, Compose/Views, React/Vue, Flutter, React Native).
- Existing UI-test target and framework, and how tests are run from the command line.
- How to launch the app with **seeded/demo data and a fixed clock** (launch arguments, env vars, a debug flag, test accounts). Without a deterministic seed the tour is flaky; if none exists, adding one is part of phase 1.
- Accessibility identifiers / test tags / `data-testid` coverage on tappable controls. Stable ids are what the tour taps; note gaps.
- OS versions: newest and minimum supported (the map shows them as variant groups). Appearances: light and dark. Device(s) and screen size.
- The app's areas (tabs, sections, flows such as onboarding, settings, modals).
- Simulators/emulators available. **Memory: run one simulator/emulator at a time**; shut each down before booting the next.
- Where the project keeps tools/tests, to place the capture code and the config.
- Where shared components live (for the component scan) and whether they are organised in tiers (atomic design or other).
- **The app's palette**, so the map looks like part of the app (it goes in the config's `theme` block; see `data-formats.md`). Read it, don't guess:
  - iOS: the asset catalog's `AccentColor.colorset` and named colours (`*.colorset/Contents.json`, light and dark appearances), or the app's theme/token code (a `Theme`, `Palette` or `Color` extension).
  - Android: `res/values/colors.xml` and `values-night/colors.xml`, the Material theme (`themes.xml`, or a Compose `lightColorScheme` / `darkColorScheme`).
  - Web: CSS custom properties on `:root`, the Tailwind config's `theme.colors`, or a design-tokens file.
  - Flutter: `ThemeData` / `ColorScheme` (light and dark). React Native: the theme object or styled-components theme.
  - Note the accent (primary/brand colour), the background, surface/card and text colours, for light and dark, and any colours the app gives its own areas (for lane colours).

## Phase 1: Capture tool
Principles of the tour test:
- **One test method per area**, each starts with a **fresh launch** (own seed), so one failure does not poison the rest. Methods run in name order, so name them with a numeric prefix.
- **Assert nothing.** A screen or control not found logs `TOUR SKIP: <screen> - <detail>` and the tour carries on. The whole tour skips unless its output-dir variable is set, so normal test runs are unaffected.
- Find controls by **stable ids**; never by position or visible text unless unavoidable (segmented controls, system menus).
- Shots are numbered across the run, `NN-name.png`, after a short settle delay. Name = screen id, kebab-case, prefixed by its area (`settings-units`) so the area grouping rule is a prefix list. Optional `-scrolled` copy: save it only if scrolling changed the screen, then scroll back.
- **manifest.jsonl of edges, kept with a STACK of open screens.** Each shot pushes its name; its `from` is the stack top *before* the push; `via` is the control tapped since the last shot. Every helper that goes back, closes, dismisses or cancels pops (never below one: the first screen of a launch has no parent). A page that could not be captured still pushes (so the later pop stays balanced). Reset the stack and `via` at the start of every test method.
- Helpers to write (names are suggestions): `tapTarget` (wait, scroll into reach, tap, set `via`, skip with a log line), `go` (tap + capture), `tap` (tap without capture), `capture`/`shot` (wait for a marker element, save, record edge), `scrollShot`, `leave` (back/cancel/swipe), `closePopup`, `leaveSheet`, `dismissMenu`, `settingsRow`-style helper for long lists.
- **Runner script**: loops variants (OS x appearance); boots one device, switches appearance, passes the output dir to the test, writes to a temp/build folder (`build/screens/<os>/<mode>/`), prints shot and skip counts, shuts the device down before the next one. Never hard-code device ids: take them from env vars.
- Per platform details (test framework, screenshots, appearance and boot commands): `platforms.md`.
- The core of the tour, in any language:

```
open = []                      # screens open now, last on top
via = null                     # id of the control tapped since the last shot
next = 1                       # shot number, runs on across the whole tour

setUp():         open = []; via = null              # each test method is a fresh launch
tap(id):         find id (skip with a log line if missing or not tappable); tap; via = id
shot(name):      write "<NN>-<name>.png"; append {n, name, from: open.last, via} to manifest.jsonl
                 (not for "-scrolled" copies); open.push(name); via = null; next += 1
skipped(name):   log "TOUR SKIP: <name> - <reason>"; open.push(name)   # the close that follows still pops
closed():        if open.length > 1: open.pop()     # every back / cancel / dismiss / close-menu helper calls it
```

  A screen's parent on the map is whatever was on top of `open` when it was saved, so a page reached from Settings links to Settings even after other pages were opened and closed before it.

## Phase 2: Run and check
Run all variants. Check: shot count per variant should match; list the `TOUR SKIP` lines; re-run only the failed test methods (`-only-testing:Target/Class/testMethod`), not the whole tour. Compare variants' counts; a screen missing in one variant gets a red dot on the map, which is acceptable but should be explained.
Known harness issue (iOS simulators, older OS): a long UI-test run can crash the app process when the test harness floods the log; the crash report mentions `__LIBTRACE_CLIENT_QUARANTINED_DUE_TO_HIGH_LOGGING_VOLUME__` and an XCTAutomationSupport os_log fault callback. It is the harness, not the app. Re-run the failed test methods alone. Avoid querying the accessibility tree repeatedly while a menu or popover covers the screen (that triggers the flood); close it first.

## Phase 3: Questions for the user (before building the map)
Show what you found, then ask only what the code cannot decide. Wait for answers.
1. Areas: grouping, lane order, display names (and optional colours).
2. Screen names: any id that should read differently on the card? (Card title = id with the area prefix removed.)
3. Which screens are the same view (several states of one view) so `views.json` maps them to one name; any shot that is a menu, popup or state rather than a screen.
4. Variants and their labels; which OS group label to show (for example "iOS 26+" for the newest and "iOS 18" for the minimum, or "Android 15", "Chrome").
5. App name and logo (optional).
6. **Colours**: show the palette you found ("accent #5f8a00 / dark #c6f24e, background #f4f5f1, cards #ffffff, text #16190f; Workout lime, Activity orange") and ask to confirm or change it. If you found nothing, ask for an accent; with none, the neutral default is used.
7. Component tiers: does the codebase use atomic design (atoms/molecules/organisms/templates) or another naming? Which folders are the shared library? Are view modifiers / extension functions a separate tier ("Modifiers")?
8. What counts as a **wrapper** (shown as a small tag in the frame band, not a block): page-level modifiers and popup presenters.
9. Frames: which template helper a screen calls decides its "frame" label (for example "Page frame", "Sheet root").
10. Anything the scan could not decide (types with the same name in two places, screens only reachable through a closure).
11. Where the config and capture scripts should live, and whether `screens-map/` is committed or git-ignored.

## Phase 4: Build the data
1. Write `screens-map.config.json` (schema: `data-formats.md`).
2. `python3 scripts/screens_map.py --config <cfg> --root <project> --init` collects the shots and manifests, drops cross-area parents and tab-opened parents, copies shots to `screens-map/assets/shots/<variant>/<id>.png`, writes `assets/screens.js`, creates `views.json` if missing, copies the page templates.
3. Fill `views.json` (screen id -> view name) by reading the code. It lists screens without a view.
4. `python3 scripts/ui_scan.py --config <cfg> --root <project>` writes `assets/ui.js`: components with tier and file; views with frame, ordered `uses`, and `parts` (the screen's own sub-views, shown for screens that use no shared components). Check the output is not thin; report scan limits.

## Phase 5: The page
Already in place from `--init`. Open `screens-map/index.html` (works from `file://`). Adjust only config/data, not the templates, unless asked. To pick up template improvements later use `--update-template`.

## Phase 6: Verify
- Headless Chrome screenshot: `"<chrome>" --headless=new --disable-gpu --window-size=1500,1000 --virtual-time-budget=8000 --screenshot=OUT.png file://.../index.html`. A deep link `index.html#<screen-id>` opens that tooltip.
- **A scrolled page screenshots blank in headless Chrome**; use a very tall window (for example 1700x2300) instead of scrolling.
- Click/key test: copy `index.html` to a temp `t.html`, append a script that dispatches clicks and `KeyboardEvent`s (open a card, press ArrowRight, pick with a number, ArrowLeft, Escape, click a chip) and writes results to `document.body.dataset`, then read it with `--dump-dom`. Delete the temp file.
- Look at the PNG: lanes, arrows touching cards, red dots, "?" marks, tooltip, both colour schemes (`--force-dark-mode` or emulate).
- Report: screens, shots per variant, skips, screens without a view, screens with missing shots.
