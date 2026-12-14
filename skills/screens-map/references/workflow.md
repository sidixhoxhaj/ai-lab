# Workflow and principles

## Phase 0: Discover (what to check in the project)
Read the repo; do not ask what you can find. Write down:
- Platform(s) and UI framework (SwiftUI/UIKit, Compose/Views, React/Vue, Flutter, React Native).
- Existing UI-test target and framework, and how tests are run from the command line.
- How to launch the app with **seeded/demo data and a fixed clock** (launch arguments, env vars, a debug flag, test accounts). Without a deterministic seed the tour is flaky; if none exists, adding one is part of phase 1.
- Accessibility identifiers / test tags / `data-testid` coverage on tappable controls. Stable ids are what the tour taps; note gaps.
- OS versions: newest and minimum supported (the map shows them as variant groups). Appearances: light and dark. Devices (form factors the project builds for: phone, tablet, watch, TV, desktop, car, headset; see `platforms.md`, Devices) and one screen size each, plus each device's poses (closed and open for a foldable, portrait and landscape where the app rotates; `platforms.md`, Poses). Check the supported orientations per device from the project files and the code that narrows them (`platforms.md`, Orientations) before the first run; a pose the app does not allow is not toured.
- The app's areas (tabs, sections, flows such as onboarding, settings, modals).
- Simulators/emulators available. **Memory: run one simulator/emulator at a time**; shut each down before booting the next.
- Where the project keeps tools/tests, to place the capture code and the config.
- Where shared components live (for the component scan) and whether they are organised in tiers (atomic design or other). Look beyond the component library too: shared view modifiers and presenters often sit in the app itself (a shell, a `Support` or `Common` folder, popup or sheet helpers). Search the app for public/extension functions on views that several screens call; list each such file for `scan.extra_component_files`.
- The layout helpers screens are built in (page chrome, sheet roots, card pages, popup presenters, fitted sheets). Search the code for what screens actually call at their top level; every helper that wraps a whole screen is a `scan.frames` entry.
- **The states each area can be in**, and how to reach each one (seed data, a launch argument, a date, a setting). See "States checklist" below.
- **The app's name and logo**: the display name from the project config (iOS `CFBundleDisplayName` / `PRODUCT_NAME` in the project or `project.yml`; Android `android:label` / `app_name`; web `package.json` name or the page `<title>`; Flutter `pubspec.yaml` and the platform configs) and the app icon at its largest size (iOS `AppIcon.appiconset`, Android `mipmap-xxxhdpi/ic_launcher*`, web the favicon or manifest icons). Prefer a vector logo if the repo has one.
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
- Shots are numbered across the run, `NN-name.png`, after a short settle delay. Name = screen id, kebab-case, prefixed by its area (`settings-units`) so the area grouping rule is a prefix list. Give each test method its own number block (100, 200, ...) so one method can be re-run alone without renumbering the rest.
- **Every saved PNG gets a manifest line**, except scroll pages. A shot without one has no parent on the map.
- **Scroll pages: the whole length of a screen.** After the shot of a screen that scrolls, `scrollShot` drags the content up by about 40% of the screen and saves `NN-name-scroll-1.png`, `-scroll-2`, ... with the screen's own number and no manifest line, until a page comes out the same as the one before (the end), with a cap (about 12). Compare small greyscale thumbnails with a tolerance (for example under 0.5% of pixels changed), not exact bytes: a live clock, a blinking caret or a progress animation in a fixed part of the screen otherwise makes every page differ and the tour scrolls to the cap. Then it drags back down in shorter steps until the screen matches the first shot again; a fling, or a long drag past the top, can pull a sheet down and dismiss it. Drag without momentum (a press-drag-hold, see `platforms.md`) so consecutive pages overlap: the builder lines them up by that overlap and stitches one full-length image, keeping fixed bars (navigation bar, tab bar, floating buttons) once. Wait for the scroll indicator to fade before each shot. Where the platform can capture a whole page itself (a browser), save `NN-name-scroll-full.png` instead. The map's tooltip shows a Full length button for these.
- Fix the clock and the status bar (for example `xcrun simctl status_bar <id> override --time 9:41`, or the platform's demo mode), so shots don't differ by time.
- On a marker that never shows, save a debug screenshot of what was on screen (outside the shot folder) with the skip line; it makes fixing the tour fast.
- **States.** A state reached by a fresh launch (empty data, first run, a rest day, an error) is not opened by any screen: record it with `stateOf: <base screen>` so the map hangs it off that screen with a dashed link instead of showing it unconnected. A state reached by tapping (a menu, a confirmation) is an ordinary shot with `from`.
- **manifest.jsonl of edges, kept with a STACK of open screens.** Each shot pushes its name; its `from` is the stack top *before* the push; `via` is the control tapped since the last shot. Every helper that goes back, closes, dismisses or cancels pops (never below one: the first screen of a launch has no parent). A page that could not be captured still pushes (so the later pop stays balanced). Reset the stack and `via` at the start of every test method.
- Helpers to write (names are suggestions): `tapTarget` (wait, scroll into reach, tap, set `via`, skip with a log line), `go` (tap + capture), `tap` (tap without capture), `capture`/`shot` (wait for a marker element, save, record edge), `scrollShot`, `leave` (back/cancel/swipe), `closePopup`, `leaveSheet`, `dismissMenu`, `settingsRow`-style helper for long lists.
- **Runner script**: loops variants (device x OS x appearance); boots one simulator or emulator, switches appearance, passes the output dir to the test, writes to a temp/build folder (`build/screens/<os>/<mode>/`, or `build/screens/<device>/<os>/<mode>/` with several devices, `build/screens/<device>/<pose>/<os>/<mode>/` with several poses; set the pose after launch and confirm it from the screenshot size), prints shot and skip counts, shuts the device down before the next one. Never hard-code device ids: take them from env vars.
- Per platform details (test framework, screenshots, appearance and boot commands): `platforms.md`.
- The core of the tour, in any language:

```
open = []                      # screens open now, last on top
via = null                     # id of the control tapped since the last shot
next = 1                       # shot number, runs on across the whole tour

setUp():         open = []; via = null              # each test method is a fresh launch
tap(id):         find id (skip with a log line if missing or not tappable); tap; via = id
shot(name):      write "<NN>-<name>.png"; append {n, name, from: open.last, via} to manifest.jsonl
                 open.push(name); via = null; next += 1
scrollShot(name): repeat: drag up ~40% (no fling); wait; if the screen is nearly unchanged (thumbnail, tolerance): stop; write "<NN>-<name>-scroll-<k>.png"
                 with the last shot's NN and no manifest line; then drag down in half steps until it matches the first shot
stateShot(name, of): after a fresh launch into another state of screen `of`: write the PNG; append
                 {n, name, stateOf: of}; open = [name]; via = null; next += 1
mark(name):      after a fresh launch back to a screen already saved: open.push(name) with no shot (so later shots get
                 the right parent without a duplicate)
skipped(name):   log "TOUR SKIP: <name> - <reason>"; open.push(name)   # the close that follows still pops
closed():        if open.length > 1: open.pop()     # every back / cancel / dismiss / close-menu helper calls it
```

  A screen's parent on the map is whatever was on top of `open` when it was saved, so a page reached from Settings links to Settings even after other pages were opened and closed before it.

### States checklist
For every area, capture each state that exists in the app, not only the filled one. Ask the user in phase 3 about any you cannot reach.
- **Empty**: no data yet (each list, each tab, each segment).
- **First run**: before any setup, and right after onboarding.
- **Filled**: typical data; and **long** data if layouts change with it (long names, many rows).
- **Error and blocked**: failed load or save, no network, permission denied, feature unavailable.
- **Other settings**: other units, locale or date format; a setting that changes the layout.
- **In progress**: a running session or upload, minimised or in the background, paused.
- **Again**: a screen that looks different on a second visit (a repeat timer, a resumed flow).
- **Every menu, sheet, confirmation and popup** a screen opens.

## Phase 2: Run and check
Run all variants. Check: shot count per variant should match; every PNG has a manifest line; list the `TOUR SKIP` lines; re-run only the failed test methods (`-only-testing:Target/Class/testMethod`), not the whole tour. Compare variants' counts; a screen missing in one variant gets a red dot on the map, which is acceptable but should be explained.
Known harness issue (iOS simulators, older OS): a long UI-test run can crash the app process when the test harness floods the log; the crash report mentions `__LIBTRACE_CLIENT_QUARANTINED_DUE_TO_HIGH_LOGGING_VOLUME__` and an XCTAutomationSupport os_log fault callback. It is the harness, not the app. Re-run the failed test methods alone. Avoid querying the accessibility tree repeatedly while a menu or popover covers the screen (that triggers the flood); close it first.

## Phase 3: Questions for the user (before building the map)
Every question is a choice to select (see "Asking the user" in `SKILL.md`), with options built from what you found and the recommended one first. For example: "2 states not reached: library-empty, settings-error" -> add seeds for both (Recommended) / leave them out / pick which.
**Take from the project, don't ask:** the app name and logo, the colours (palette and area colours), the variant labels (from the OS versions and devices you ran), the area grouping and lane order (from the tabs and navigation), the screen names (from the tour ids), which screens share a view (from the code), the component tiers (from the library's folders; modifiers outside them are "Modifiers"), the wrappers and frames (from the helpers screens call), and where the tool and config live (next to the project's own tests and tools). Write them into the config and list them in the summary, so the user can correct anything afterwards. A value the user gave in the start prompt wins.

Ask only what neither the project nor the start prompt settles, and wait for the answers. Typically:
1. States from the checklist the tour could not reach: add seeds or launch arguments for them, or leave them out?
2. Real ambiguities the code cannot decide: two areas that could be one, a screen that could belong to either of two areas, types with the same name in two places, screens only reachable through a closure.
3. Whether the screenshots are committed, if the start prompt did not say. Default: commit the page and data, git-ignore `screens-map/assets/shots/` (screenshots grow the repository on every run); say how large the shots are.
If nothing is open, say so and go on to phase 4.

Lane colours: every lane gets its own colour; when the app gives areas a meaning colour (workout lime, activity orange), use shades of it so lanes that share a meaning stay distinct. Variant labels: the OS as run ("iOS 26", "iOS 18", "Android 15", "watchOS 11", "Wear OS 5"), from the simulator's runtime, not a guess. Device labels: the platform's own names ("iPhone", "iPad", "Apple Watch", "Pixel", "Wear OS", "Android TV"). A device's own tour usually has its own test target and its own areas; put them in the same `areas` list, and lanes with no screen on a device do not show there.

## Phase 4: Build the data
1. Write `screens-map.config.json` (schema: `data-formats.md`).
2. `python3 scripts/screens_map.py --config <cfg> --root <project> --init` collects the shots and manifests, drops cross-area parents and tab-opened parents, copies shots to `screens-map/assets/shots/<variant>/<id>.png`, writes `assets/screens.js`, creates `views.json` if missing, copies the page templates.
3. Fill `views.json` (screen id -> view name) by reading the code. It lists screens without a view. Every view named there is scanned as a screen, so keep `scan.screen_suffixes` narrow (`Screen`, `Page`, `Sheet`); a broad suffix such as `View` makes sub-views into screens and stops them being folded into the screen that holds them.
4. `python3 scripts/ui_scan.py --config <cfg> --root <project>` writes `assets/ui.js`: components with tier and file; views with frame, ordered `uses`, and `parts` (the screen's own sub-views, shown for screens that use no shared components). It leaves out names nearly every screen uses (`scan.max_share`) and, for SwiftUI, types that draw nothing (tokens, icon enums, logic). Read what it prints:
   - many screens on the default frame: a layout helper is missing from `scan.frames`;
   - components no screen uses: real dead code, or a file missing from `extra_component_files`, or a name the scan cannot see;
   - views.json names not found: a typo or a view outside `source_roots`.
   Check the output is not thin; report scan limits.

## Phase 5: The page
Already in place from `--init`. Open `screens-map/index.html` (works from `file://`). Adjust only config/data, not the templates, unless asked. To pick up template improvements later use `--update-template`.

## Phase 6: Verify
- Headless Chrome screenshot: `"<chrome>" --headless=new --disable-gpu --window-size=1500,1000 --virtual-time-budget=8000 --screenshot=OUT.png file://.../index.html`. A deep link `index.html#<screen-id>` opens that tooltip.
- **A scrolled page screenshots blank in headless Chrome**; use a very tall window (for example 1700x2300) instead of scrolling.
- Click/key test: copy `index.html` to a temp `t.html`, append a script that dispatches clicks and `KeyboardEvent`s (open a card, press ArrowRight, pick with a number, ArrowLeft, Escape, click a chip) and writes results to `document.body.dataset`, then read it with `--dump-dom`. Delete the temp file.
- Look at the PNG: lanes, arrows touching cards, red dots, "?" marks, tooltip, both colour schemes (`--force-dark-mode` or emulate).
- Report: screens, shots per variant, skips, screens without a view, screens with missing shots, states from the checklist not captured.

## Phase 7: Document it in the project
The map is only useful if the next person (or agent) knows how to refresh it. In the project's own docs, next to its other commands:
- how to run the tour (the runner script, the env vars for the device ids, how to re-run one method);
- how to rebuild the map (the two script commands with the config path; where the skill must be installed for them);
- where the output is and what is committed.
Follow the project's doc conventions. If it has a docs agent or skill (for example a docs-keeper agent), hand the change to it. Tell the user which files changed.
