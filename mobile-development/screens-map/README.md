# screens-map

A Claude Code skill that maps every screen of an app. Starting from zero in any app project it checks the project, builds a screenshot tour (UI test), saves the shots into `screens-map/`, asks you what is unclear, and then builds an interactive page: a screen flow (one lane per area, arrows for "opens"), a tooltip per screen with all screenshots (light and dark, several OS versions) and a layout skeleton, and a component filter that lights every screen using a component.

Works for iOS (XCUITest), Android (instrumented tests, Maestro), web (Playwright), Flutter (integration_test) and React Native (Detox, Maestro). The shipped component scanner understands SwiftUI, Jetpack Compose, React and Flutter, and has one place to add more.

## The page

- Lanes per area, in the order you choose; cards the same height; a red dot on a card with missing shots, a grey "?" on a screen not yet linked to a view.
- Click a card: a tooltip beside it with the view it is built from, one card per OS group (Light | Dark), and a Layout card (phone skeleton with the components in on-screen order).
- Keyboard: left/right to follow the flow, up/down and numbers to pick among several, Enter, Esc.
- Component filter (tier tabs, wrapping chips with counts); header size slider and search; light and dark; `index.html#<screen-id>` deep link. No storage of any kind.

## Install

Copy this folder to `~/.claude/skills/screens-map/` (all projects) or `<project>/.claude/skills/screens-map/` (one project). Then ask Claude, for example: "map every screen of this app".

## Try the example

```
open examples/demo-app/screens-map/index.html
```

Rebuild it: `cd examples/demo-app && python3 ../make_demo.py && python3 ../../scripts/ui_scan.py --config screens-map.config.json && python3 ../../scripts/screens_map.py --config screens-map.config.json --update-template`

## Requirements

- Python 3 (standard library only).
- A headless Chrome, for the checks only.
- The platform's UI-test tooling (Xcode, Android SDK, Playwright, ...). One simulator/emulator at a time.
- A browser with `corner-shape` (Chrome 139+) gets squircle corners; others get round corners.

## Layout

`SKILL.md` workflow, `references/` (workflow, page-spec, platforms, data-formats), `templates/` (the page), `scripts/` (`screens_map.py`, `ui_scan.py`, `examples/` for the capture runners), `examples/` (a demo data set).

## Licence

MIT. See [LICENSE](../../LICENSE) at the root of this repository.
