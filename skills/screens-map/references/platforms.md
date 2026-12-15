# Per platform

For every platform: (a) drive the app to each screen with stable ids, (b) save a PNG per screen into `<out>/<device>/<os>/<mode>/NN-name.png` (drop `<device>/` when there is only one; add `<pose>/` after it for a device with several poses), (c) write `manifest.jsonl`, (d) loop device x pose x OS x appearance, one simulator or emulator at a time, (e) scan components. The manifest and stack logic are identical everywhere (see `workflow.md`).

## Devices
A device is a form factor the app runs on, each with its own screens and flow: the map shows one device at a time (a Device switch at the top), and under it the OS versions and appearances. List the ones the project builds for (its targets, manifests and build settings), then ask which to tour. Common ones:
- **Apple:** iPhone, iPad, Mac (native, Catalyst or "Designed for iPad"), Apple Watch, Apple TV, Apple Vision Pro, CarPlay. Simulators exist for all; CarPlay runs as an external display of the iPhone simulator (I/O > External Displays > CarPlay), so tour it from the iPhone run. Watch and TV apps are their own UI-test targets.
- **Android:** phone, foldable (folded and unfolded can be two devices), tablet, Wear OS, Android TV / Google TV, Android Auto (the Desktop Head Unit) and Android Automotive OS, ChromeOS or desktop windows, Android XR. Each has its own emulator system image; pick the AVD per device.
- **Web:** mobile, tablet and desktop viewports, or named devices from the test tool's device list.
- **Flutter / React Native:** the devices of the host platforms they ship to.
- **Anything else** (a car head unit, a kiosk, an embedded screen): one device per distinct screen size or input model.
Two sizes of the same form factor (a small and a large phone) are usually one device: choose one, unless the user wants both. Use the platform's own names as labels ("iPhone", "Apple Watch", "Wear OS"). A screen with the same id on two devices is two screens, one per device's map.

## Poses
A pose is a posture plus an orientation in which one device shows a different screen size: the map shows one pose at a time (a Pose switch next to the Device switch). Tour every pose the app supports, and only those (an app locked to portrait has no landscape pose): check the orientations first (below), before writing or running the tour.
- **Foldables:** closed and open (flat) only, not half-open (tabletop, book or laptop postures), unless the user asks for them. Per orientation the app allows: a book-style foldable is usually closed portrait, open portrait and open landscape (closed landscape too when the app rotates on the cover screen); a flip phone is closed (the cover screen) and open portrait.
- **Tablets and desktop windows:** portrait and landscape (and a narrow and a wide window when the app adapts to window size).
- **Phones:** portrait, plus landscape only when the app rotates.
- **Watch, TV, car, headset:** one pose.
### Orientations: check before running
Read which orientations the app allows, per device, from the project, then confirm on the simulator or emulator (rotate, screenshot, check the size). A static list can be narrowed at run time, so look for both:
- **iOS / iPadOS:** `UISupportedInterfaceOrientations` and `UISupportedInterfaceOrientations~ipad` in Info.plist, or the build settings that generate it (`INFOPLIST_KEY_UISupportedInterfaceOrientations_iPhone` / `_iPad`, an XcodeGen `project.yml`, the target's General tab); `UIRequiresFullScreen`; then code that narrows it: `application(_:supportedInterfaceOrientationsFor:)` in the app delegate, `supportedInterfaceOrientations` overrides on view controllers, `requestGeometryUpdate`. A foldable runs with the iPhone idiom, so its list is the iPhone one unless code decides by screen size. watchOS and tvOS have one orientation.
- **Android:** `android:screenOrientation` on each `<activity>` in `AndroidManifest.xml` (and `resizeableActivity`), `setRequestedOrientation(...)` in code, Compose or fragment code that locks it. From Android 16 (target SDK 36), on large screens (smallest width 600 dp and up: tablets, open foldables) the system ignores orientation and resizability locks, so an app locked to portrait still has a landscape open pose there. Wear OS, TV and Automotive have one orientation.
- **Flutter:** `SystemChrome.setPreferredOrientations` in Dart, plus the iOS and Android files above.
- **React Native:** the iOS and Android files above; with Expo, `orientation` in `app.json` / `app.config.*`.
- **Web:** usually any; look for `screen.orientation.lock` or a "rotate your device" screen.
Report the result per device in the phase 0 summary (for example "phone: portrait only; tablet: all; foldable: closed portrait, open portrait and landscape") and build the pose list from it.

### Reaching each pose
Found on the simulator or emulator before writing the tour (do not assume):
- **iOS simulator:** a foldable device type can have several built-in displays. `xcrun devicectl device info displays --device <udid>` (Xcode 27 and later; `devicectl` drives simulators too) lists each with its size, orientation and whether it is `active`; `xcrun simctl io <udid> enumerate` lists them by name (`primary`, `primary-1`...) and `xcrun simctl io <udid> screenshot --display=<name> out.png` captures one. Divide a display's size by the scale to know which pose it is. Orientation: `xcrun devicectl device orientation set --device <udid> landscapeLeft` (or `XCUIDevice.shared.orientation` in a UI test); rotating does not open a foldable, and powering a display off with `simctl io ... screenConfig` does not switch the active one. `simctl` and `devicectl` cannot fold or open a foldable, and UIKit's `UIHinge` is read-only. The simulator window's pose buttons (DeviceHub's Closed / Partially Open / Open in Xcode 27.1+) send a private HID event; to script it, use the XCUIAutomation hinge API where the Xcode has it (reported as `XCUIDevice.shared.hinge` / `XCUIHinge.angle` from Xcode 27.3; check the SDK), or a CLI that sends the same event (for example `hinge open` / `hinge close` / `hinge orient landscape-left`, github.com/artemnovichkov/hinge; ask the user before installing a third-party tool). Set the pose before each run and confirm with `info displays` which display is `active`.
- **Which display the test captures:** `XCUIScreen.main` can stay the outer display while the app is on the inner one, giving black shots. `XCUIScreen.screens` lists every display (on the iPhone Duo, 0 = outer, 1 = inner); pass the index to the test (an env var) for the open poses and check the first shot. A foldable's inner display may be wide in the device's "portrait" orientation: name poses by the shot's shape (tall = open portrait), not by the orientation value. A rotated shot may keep the display's native pixels and carry an EXIF orientation tag; browsers and `screens_map.py` honour it, but other tools may not. `XCUIScreen.main` captures only the main display: when the pose moves the app to another display, use `XCUIScreen.screens` or `simctl io ... --display`.
- **Android emulator:** foldable AVDs (for example the 7.6" and 8" fold devices and the flip profile in the AVD manager, or the Resizable emulator) fold with `adb emu fold` / `adb emu unfold`, or `adb shell cmd device_state print-states` then `adb shell cmd device_state state <id>`. In a test, the Espresso Device API: `onDevice().setClosedMode()`, `setFlatMode()`, `setScreenOrientation(ScreenOrientation.LANDSCAPE)`. Orientation from the shell: `adb shell settings put system accelerometer_rotation 0` then `adb shell settings put system user_rotation 1`. A flip phone's cover screen is a second display: `adb shell dumpsys display` lists displays and `adb exec-out screencap -d <display-id> -p` captures one.
- **Web:** a pose is a viewport (portrait and landscape sizes of the target device).
Label poses plainly ("Closed", "Open portrait", "Open landscape"). The screens and flow are the device's; a screen the tour cannot reach in one pose shows a red dot there.

## iOS (XCUITest + simctl)
- Capture: an XCTestCase `ScreenTour...` with one `test01...` method per area. Screenshot with `XCUIScreen.main.screenshot().pngRepresentation`. Ids: `.accessibilityIdentifier("area.control")`. Seed and clock via launch arguments.
- Pass the output dir: `TEST_RUNNER_SCREEN_TOUR_DIR=<dir> xcodebuild test ...` (xcodebuild strips the `TEST_RUNNER_` prefix; the test reads `SCREEN_TOUR_DIR`). Skip the test when it is unset.
- Appearance: `xcrun simctl ui <udid> appearance light|dark`. Boot: `xcrun simctl boot <udid>; xcrun simctl bootstatus <udid>`; shut down: `xcrun simctl shutdown <udid>`. Device ids from `xcrun simctl list devices`, passed through env vars, never committed.
- Test one class: `-only-testing:<UITestTarget>/<Class>`; re-run one method with `/<method>`. Use `-derivedDataPath build/DerivedData` and `CODE_SIGNING_ALLOWED=NO` for simulators.
- Scroll pages: `app.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.72)).press(forDuration: 0.01, thenDragTo: <dy 0.32>, withVelocity: .slow, thenHoldForDuration: 0.4)` scrolls with no fling (a short press, so no context menu); `swipeUp()` flings and pages often stop overlapping. Compare `pngRepresentation` with the page before to find the end; wait about a second first, or the fading scroll indicator keeps pages different. Drag from the window, not the `app` element: on a second display (a foldable's inner screen, `XCUIScreen.screens[1]`) a drag from the app's own coordinates is lost, so the tour ends up with no pages there. A sheet at a medium detent grows before it scrolls: open it at its large detent or accept stacked pages.
- Every other gesture goes through the window too: scrolling an element into view before a tap (drag down until it is hittable or the screen stops moving, then back up), dismissing a sheet, swiping a pager. `app.swipeUp()`, `app.swipeDown()` and `app.coordinate(...)` are lost on a second display, so a tour there skips everything below the fold. Go back with `app.buttons["BackButton"]` wherever it is, not the navigation bar's first button: a toolbar menu can come first, and on a wide layout the back button can sit outside the bar. After a branch, check the group's start screen is back before the next step.
- System menus and popovers: find them with `app.menuItems`, `app.otherElements["PopoverDismissRegion"]`; close with a tap beside them, not a swipe.
- Scan: adapter `swiftui` (public `struct X: View`, `public extension View { func name() }`; tiers from folder names if the library uses Atoms/Molecules/Organisms/Templates).

## Android
- Capture: an instrumented test (UiAutomator: `UiDevice.takeScreenshot(File)`; or Compose test `onNodeWithTag(..).performClick()` plus `captureToImage()`; or Espresso). Use `testTag` / content descriptions as ids. Alternatively Maestro flows with `takeScreenshot: NN-name` and `tapOn: {id: ...}`, then derive the manifest from the flow order (or write it in a small wrapper).
- Run: `adb shell am instrument -w -e class <TestClass> -e screenTourDir /sdcard/Download/tour <pkg>.test/androidx.test.runner.AndroidJUnitRunner`; pull: `adb pull /sdcard/Download/tour <out>`. Or `adb exec-out screencap -p > NN-name.png`.
- Scroll pages: `UiDevice.swipe(x, y1, x, y2, steps)` with many steps (about 100) drags slowly with no fling, as does `adb shell input swipe x y1 x y2 1500`; Compose tests can `performTouchInput { swipeUp(durationMillis = 1500) }`. Compare with the page before to find the end.
- Dark mode: `adb shell cmd uimode night yes` / `no`. Emulator: `emulator -avd <name> -no-snapshot-save`; wait with `adb wait-for-device` and `adb shell getprop sys.boot_completed`. One emulator at a time; `adb emu kill` after.
- OS versions: one AVD per API level (newest and minimum SDK), per device (phone, tablet, Wear OS, TV and Automotive each need their own system image).
- Wear OS and TV: a separate app module or flavour usually has its own instrumented test; Android Auto screens show on the Desktop Head Unit (`adb forward tcp:5277 tcp:5277`, then `desktop-head-unit`), not on the phone, so `adb exec-out screencap` misses them: screenshot the DHU window (or its `screenshot` command) instead. Android Automotive OS has its own emulator image and is toured like a phone.
- Scan: adapter `compose` (`@Composable fun Name(`, `fun Modifier.name(`). Views/XML projects: write a new adapter.

## Web
- Capture: Playwright (any language). `browser.newContext({ colorScheme: 'dark', viewport })`, `page.screenshot({path})`; for the whole length save `page.screenshot({path: 'NN-name-scroll-full.png', fullPage: true})` next to the normal shot (an inner scroll container needs pages instead, or a tall viewport). Ids: `data-testid`. "OS variants" become browsers or viewports (for example Desktop / Mobile). Dark mode via `colorScheme`; one browser at a time is not needed but keep contexts few.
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
