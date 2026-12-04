# screens-map

A Claude Code skill that maps every screen of an app. Starting from zero in any app project it checks the project, builds a screenshot tour (UI test), saves the shots into `screens-map/`, asks you what is unclear, and then builds an interactive page: a screen flow (one lane per area, arrows for "opens"), a tooltip per screen with all screenshots (light and dark, several OS versions) and a layout skeleton, and a component filter that lights every screen using a component.

Works for iOS (XCUITest), Android (instrumented tests, Maestro), web (Playwright), Flutter (integration_test) and React Native (Detox, Maestro). The shipped component scanner understands SwiftUI, Jetpack Compose, React and Flutter, and has one place to add more.

## The page

- Lanes per area, in the order you choose; cards the same height; a red dot on a card with missing shots, a grey "?" on a screen not yet linked to a view.
- Click a card: a tooltip beside it with the view it is built from, one card per OS group (Light | Dark), and a Layout card (phone skeleton with the components in on-screen order).
- Keyboard: left/right to follow the flow, up/down and numbers to pick among several, Enter, Esc.
- Component filter (tier tabs, wrapping chips with counts) with a Screens Light | Dark switch for the cards' screenshots; header size slider, search and a sun/moon button for the page's own light/dark (the one setting it remembers); `index.html#<screen-id>` deep link.

## Install

Copy this folder to `~/.claude/skills/screens-map/` (all projects) or `<project>/.claude/skills/screens-map/` (one project). Then ask Claude, for example: "map every screen of this app".

## Start prompt

Paste this into Claude Code at the root of your app's project. Fill in what you already know and delete the rest; anything left out is found in the code or asked.

```text
Use the screens-map skill to map every screen of this app.

Go through the phases in order: check the project and report what you found, build the capture tool, run it, then ask me
everything you can't settle from the code before you build the map. Don't build the map until I've answered.

What I know already (optional):
- Platform and OS versions to cover: <e.g. iOS 26 and the minimum, iOS 18>
- Appearances: <light and dark>
- Devices or simulators to use: <e.g. iPhone 17 Pro>
- How to start the app with demo data: <launch argument, test account, or "find it">
- Areas, in order: <e.g. Onboarding, Home, Library, Stats, Profile, Settings>
- Brand: <app name, logo path, accent colour, or "read it from the app">
- Where the tool and config should live: <e.g. Tools/>, and whether screens-map/ is committed: <yes/no>

Run one simulator or emulator at a time.
```

## Example

A worked example (config, manifest lines, `views.json`, the resulting folder) is at the end of `references/data-formats.md`.

## Requirements

- Python 3 (standard library only).
- A headless Chrome, for the checks only.
- The platform's UI-test tooling (Xcode, Android SDK, Playwright, ...). One simulator/emulator at a time.
- A browser with `corner-shape` (Chrome 139+) gets squircle corners; others get round corners.

## Layout

`SKILL.md` workflow, `references/` (workflow, page-spec, platforms, data-formats), `templates/` (the page), `scripts/` (`screens_map.py`, `ui_scan.py`).

## Licence

MIT. See [LICENSE](../../LICENSE) at the root of this repository.
