# Per platform

For every platform: (a) drive the app to each screen with stable ids, (b) save a PNG per screen into `<out>/<os>/<mode>/NN-name.png`, (c) write `manifest.jsonl`, (d) loop OS x appearance one device at a time, (e) scan components. The manifest and stack logic are identical everywhere (see `workflow.md`).

## iOS (XCUITest + simctl)
- Capture: an XCTestCase `ScreenTour...` with one `test01...` method per area. Screenshot with `XCUIScreen.main.screenshot().pngRepresentation`. Ids: `.accessibilityIdentifier("area.control")`. Seed and clock via launch arguments.
- Pass the output dir: `TEST_RUNNER_SCREEN_TOUR_DIR=<dir> xcodebuild test ...` (xcodebuild strips the `TEST_RUNNER_` prefix; the test reads `SCREEN_TOUR_DIR`). Skip the test when it is unset.
- Appearance: `xcrun simctl ui <udid> appearance light|dark`. Boot: `xcrun simctl boot <udid>; xcrun simctl bootstatus <udid>`; shut down: `xcrun simctl shutdown <udid>`. Device ids from `xcrun simctl list devices`, passed through env vars, never committed.
- Test one class: `-only-testing:<UITestTarget>/<Class>`; re-run one method with `/<method>`. Use `-derivedDataPath build/DerivedData` and `CODE_SIGNING_ALLOWED=NO` for simulators.
- System menus and popovers: find them with `app.menuItems`, `app.otherElements["PopoverDismissRegion"]`; close with a tap beside them, not a swipe.
- Scan: adapter `swiftui` (public `struct X: View`, `public extension View { func name() }`; tiers from folder names if the library uses Atoms/Molecules/Organisms/Templates).

## Android
- Capture: an instrumented test (UiAutomator: `UiDevice.takeScreenshot(File)`; or Compose test `onNodeWithTag(..).performClick()` plus `captureToImage()`; or Espresso). Use `testTag` / content descriptions as ids. Alternatively Maestro flows with `takeScreenshot: NN-name` and `tapOn: {id: ...}`, then derive the manifest from the flow order (or write it in a small wrapper).
- Run: `adb shell am instrument -w -e class <TestClass> -e screenTourDir /sdcard/Download/tour <pkg>.test/androidx.test.runner.AndroidJUnitRunner`; pull: `adb pull /sdcard/Download/tour <out>`. Or `adb exec-out screencap -p > NN-name.png`.
- Dark mode: `adb shell cmd uimode night yes` / `no`. Emulator: `emulator -avd <name> -no-snapshot-save`; wait with `adb wait-for-device` and `adb shell getprop sys.boot_completed`. One emulator at a time; `adb emu kill` after.
- OS versions: one AVD per API level (newest and minimum SDK).
- Scan: adapter `compose` (`@Composable fun Name(`, `fun Modifier.name(`). Views/XML projects: write a new adapter.

## Web
- Capture: Playwright (any language). `browser.newContext({ colorScheme: 'dark', viewport })`, `page.screenshot({path})`. Ids: `data-testid`. "OS variants" become browsers or viewports (for example Desktop / Mobile). Dark mode via `colorScheme`; one browser at a time is not needed but keep contexts few.
- The stack: push on `goto`/click-through, pop on back/close; write manifest with `fs.appendFileSync`.
- Scan: adapter `react` (exported capitalised components, JSX tags). Vue/Svelte: add an adapter.

## Flutter
- Capture: `integration_test` with `IntegrationTestWidgetsFlutterBinding.takeScreenshot(name)` (needs the driver's `onScreenshot` callback to write the file) run by `flutter drive --driver=test_driver/integration_test.dart --target=integration_test/screen_tour_test.dart -d <device>`. Ids: `Key('area.control')` and `find.byKey`. Dark mode: set `themeMode` through a dart-define, or the device's appearance.
- Scan: adapter `flutter` (`class X extends StatelessWidget|StatefulWidget`).

## React Native
- Capture: Detox (`device.takeScreenshot('NN-name')` into the artifacts folder; `element(by.id(..)).tap()`; `device.setURLBlacklist`, `launchApp({newInstance:true, launchArgs})`) or Maestro (as Android). Dark mode: `xcrun simctl ui ... appearance` / `adb shell cmd uimode night yes`.
- Scan: adapter `react`.

## Component tier model
1. If the shared library already uses atomic design folders (atoms, molecules, organisms, templates), map folder -> tier in `scan.component_roots[].tier_by_folder`.
2. Otherwise ask the user (phase 3): their own tier names, or a single tier.
3. A **Modifiers** tier holds view modifiers / extension functions (SwiftUI `extension View`, Compose `Modifier.x()`): set `scan.modifier_tier`.
4. Everything else is **Helpers**.
Tiers are free ids with labels; nothing in the page is tied to atomic design.

## Adding an adapter
Subclass `Adapter` in `scripts/ui_scan.py`: `globs`, `strip(text)`, `public_components(text)` (names a library file offers; modifiers as `name()`), `declarations(text)` (`{name, is_view, body, type}` per view in app source), register it in `ADAPTERS`.
