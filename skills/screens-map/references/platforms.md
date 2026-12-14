# Per platform

For every platform: (a) drive the app to each screen with stable ids, (b) save a PNG per screen into `<out>/<device>/<os>/<mode>/NN-name.png` (drop `<device>/` when there is only one), (c) write `manifest.jsonl`, (d) loop device x OS x appearance, one simulator or emulator at a time, (e) scan components. The manifest and stack logic are identical everywhere (see `workflow.md`).

## Devices
A device is a form factor the app runs on, each with its own screens and flow: the map shows one device at a time (a Device switch at the top), and under it the OS versions and appearances. List the ones the project builds for (its targets, manifests and build settings), then ask which to tour. Common ones:
- **Apple:** iPhone, iPad, Mac (native, Catalyst or "Designed for iPad"), Apple Watch, Apple TV, Apple Vision Pro, CarPlay. Simulators exist for all; CarPlay runs as an external display of the iPhone simulator (I/O > External Displays > CarPlay), so tour it from the iPhone run. Watch and TV apps are their own UI-test targets.
- **Android:** phone, foldable (folded and unfolded can be two devices), tablet, Wear OS, Android TV / Google TV, Android Auto (the Desktop Head Unit) and Android Automotive OS, ChromeOS or desktop windows, Android XR. Each has its own emulator system image; pick the AVD per device.
- **Web:** mobile, tablet and desktop viewports, or named devices from the test tool's device list.
- **Flutter / React Native:** the devices of the host platforms they ship to.
- **Anything else** (a car head unit, a kiosk, an embedded screen): one device per distinct screen size or input model.
Two sizes of the same form factor (a small and a large phone) are usually one device: choose one, unless the user wants both. Use the platform's own names as labels ("iPhone", "Apple Watch", "Wear OS"). A screen with the same id on two devices is two screens, one per device's map.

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
- OS versions: one AVD per API level (newest and minimum SDK), per device (phone, tablet, Wear OS, TV and Automotive each need their own system image).
- Wear OS and TV: a separate app module or flavour usually has its own instrumented test; Android Auto screens show on the Desktop Head Unit (`adb forward tcp:5277 tcp:5277`, then `desktop-head-unit`), not on the phone, so `adb exec-out screencap` misses them: screenshot the DHU window (or its `screenshot` command) instead. Android Automotive OS has its own emulator image and is toured like a phone.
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
