import XCTest

/// A visual tour for the screen map. Each screen is saved as one PNG in the folder named by `SCREEN_TOUR_DIR`
/// (pass `TEST_RUNNER_SCREEN_TOUR_DIR` to xcodebuild). It asserts nothing: a screen or control that is not found is
/// printed as `TOUR SKIP: <name> - <detail>` and the tour carries on. Without the variable every test skips.
/// One test method per area, each with a fresh launch. Replace the ids and the `launch` arguments with your app's.
final class ScreenTourUITests: XCTestCase {
    private let outputDir = ProcessInfo.processInfo.environment["SCREEN_TOUR_DIR"]

    override func setUpWithError() throws {
        continueAfterFailure = true
        try XCTSkipIf(outputDir == nil, "Set SCREEN_TOUR_DIR to save the screen tour")
        // Each method starts from a fresh launch, so its first screen has no parent.
        MainActor.assumeIsolated { TourShots.open = []; TourShots.via = nil }
    }

    // MARK: - Tour methods (one per area; the names order them)

    @MainActor
    func test01Home() {
        let app = launch()
        capture(app, "home", marker: "home.screen", scrolled: true)
        go(app, "home.search", as: "home-search", marker: "search.screen")
        leave(app)
        go(app, "home.profile", as: "home-profile", marker: "profile.screen")
    }

    @MainActor
    func test02Settings() {
        let app = launch()
        go(app, "tab.settings", as: "settings", marker: "settings.screen", scrolled: true)
        go(app, "settings.theme", as: "settings-theme")
        leave(app)
    }

    // MARK: - Launch

    /// Launch with seeded demo data and a fixed clock, whatever your app offers (arguments, environment).
    @MainActor
    private func launch(_ extra: [String] = []) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-ui-testing", "-fixed-now", "2026-01-05T12:00:00Z"] + extra   // replace
        app.launch()
        return app
    }

    // MARK: - Finding and saving

    @MainActor
    private func element(_ app: XCUIApplication, _ id: String) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: id).firstMatch
    }

    private func skip(_ name: String, _ detail: String) { print("TOUR SKIP: \(name) - \(detail)") }

    /// Waits for the target, scrolls it into reach, taps it and remembers the control as `via`.
    @MainActor
    @discardableResult
    private func tapTarget(_ app: XCUIApplication, _ target: XCUIElement, id: String, as name: String) -> Bool {
        guard target.waitForExistence(timeout: 6) else { skip(name, "\(id) not found"); return false }
        for _ in 0..<6 where !target.isHittable { app.swipeUp(velocity: .slow) }
        guard target.isHittable else { skip(name, "\(id) not hittable"); return false }
        target.tap()
        TourShots.via = id
        return true
    }

    @MainActor
    @discardableResult
    private func tap(_ app: XCUIApplication, _ id: String, as name: String) -> Bool {
        tapTarget(app, element(app, id), id: id, as: name)
    }

    /// Taps the control and saves the screen it opens. With `marker`, the screen must show that id first.
    @MainActor
    private func go(_ app: XCUIApplication, _ id: String, as name: String, marker: String? = nil, scrolled: Bool = false) {
        guard tapTarget(app, element(app, id), id: id, as: name) else {
            TourShots.open.append(name)   // a skipped page still pushes, so the stack stays balanced
            return
        }
        capture(app, name, marker: marker, scrolled: scrolled)
    }

    /// Saves `NN-name.png` after a short settle. The number runs on across the whole tour.
    @MainActor
    private func shot(_ name: String) {
        guard let outputDir else { return }
        Thread.sleep(forTimeInterval: 0.8)
        try? FileManager.default.createDirectory(atPath: outputDir, withIntermediateDirectories: true)
        let number = String(format: "%02d", TourShots.next)
        TourShots.next += 1
        let url = URL(fileURLWithPath: outputDir).appendingPathComponent("\(number)-\(name).png")
        try? XCUIScreen.main.screenshot().pngRepresentation.write(to: url)
        recordEdge(name, number: number)
    }

    /// Appends {"n","name","from","via"} to manifest.jsonl, then pushes the screen on the stack.
    @MainActor
    private func recordEdge(_ name: String, number: String) {
        guard let outputDir, !name.hasSuffix("-scrolled") else { return }
        let entry: [String: String?] = ["n": number, "name": name, "from": TourShots.open.last, "via": TourShots.via]
        guard let data = try? JSONSerialization.data(withJSONObject: entry.compactMapValues { $0 }, options: [.sortedKeys]),
              let line = String(data: data, encoding: .utf8) else { return }
        let url = URL(fileURLWithPath: outputDir).appendingPathComponent("manifest.jsonl")
        if let handle = try? FileHandle(forWritingTo: url) {
            handle.seekToEndOfFile(); handle.write(Data((line + "\n").utf8)); try? handle.close()
        } else {
            try? (line + "\n").write(to: url, atomically: true, encoding: .utf8)
        }
        TourShots.open.append(name)
        TourShots.via = nil
    }

    /// The screen on top was closed: the next shot's parent is the screen under it. The first screen stays.
    private func closed() { if TourShots.open.count > 1 { TourShots.open.removeLast() } }

    /// Saves the screen once `marker` is on it (a skip line when it is not). With `scrolled`, also a scrolled copy.
    @MainActor
    @discardableResult
    private func capture(_ app: XCUIApplication, _ name: String, marker: String? = nil, scrolled: Bool = false,
                         wait: TimeInterval = 6) -> Bool {
        if let marker, !element(app, marker).waitForExistence(timeout: wait) {
            skip(name, "\(marker) not on screen")
            TourShots.open.append(name)   // still pushes
            return false
        }
        shot(name)
        if scrolled { scrollShot(app, name) }
        return true
    }

    /// A second shot, only when scrolling moved something; then scrolls back.
    @MainActor
    private func scrollShot(_ app: XCUIApplication, _ name: String) {
        let before = XCUIScreen.main.screenshot().pngRepresentation
        app.swipeUp()
        Thread.sleep(forTimeInterval: 0.8)
        guard before != XCUIScreen.main.screenshot().pngRepresentation else { return }
        shot("\(name)-scrolled")
        app.swipeDown()
        Thread.sleep(forTimeInterval: 0.4)
    }

    // MARK: - Leaving screens (each pops the stack)

    /// A tap beside an open menu or popover closes it. A swipe could hit the page under it.
    @MainActor
    private func dismissMenu(_ app: XCUIApplication) {
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.1, dy: 0.95)).tap()
        Thread.sleep(forTimeInterval: 0.5)
        closed()
    }

    /// Leaves a pushed page or sheet: Cancel, else the navigation bar's back button, else a swipe down.
    @MainActor
    private func leave(_ app: XCUIApplication) {
        closed()
        let cancel = app.buttons["Cancel"].firstMatch
        if cancel.exists && cancel.isHittable { cancel.tap(); return }
        let back = app.navigationBars.buttons.firstMatch
        if back.exists && back.isHittable && !["Done", "Close"].contains(back.label) { back.tap(); return }
        app.swipeDown()
    }

    /// Closes a popup by the first of its close ids that is on screen, else `leave`.
    @MainActor
    private func closePopup(_ app: XCUIApplication, _ ids: [String]) {
        for id in ids {
            let close = element(app, id)
            if close.waitForExistence(timeout: 2), close.isHittable { close.tap(); closed(); return }
        }
        leave(app)
    }
}

/// The screens open now (last on top, scrolled copies left out) and the control tapped since the last shot.
/// A shot's parent on the map is the screen on top when it was saved.
private enum TourShots {
    static var next = 1
    static var open: [String] = []
    static var via: String?
}
