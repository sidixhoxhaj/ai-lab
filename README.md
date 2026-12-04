# Skills

Skills for [Claude Code](https://claude.com/claude-code), grouped by category. Each skill is one folder inside its category.

## Categories

| Category | Folder | Skills |
|---|---|---|
| Mobile Development | `mobile-development/` | [screens-map](mobile-development/screens-map/) |

## The skills

- **[screens-map](mobile-development/screens-map/)** (Mobile Development): screenshots every screen of an app, in light and dark and on several OS versions, and builds a clickable screen-flow page: one lane per area, arrows for what opens what, all screenshots of a screen side by side, and the components each screen is built from. Works for iOS, Android, web, Flutter and React Native.

### Start prompt for screens-map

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

## Install

Copy a skill's folder into `~/.claude/skills/` (for all your projects) or into a project's `.claude/skills/` (for that project only):

```sh
git clone https://github.com/sidixhoxhaj/skills.git
cp -R skills/mobile-development/screens-map ~/.claude/skills/
```

Then ask Claude Code for it in plain words, for example "map every screen of this app", or paste the start prompt above.

## Licence

MIT. See [LICENSE](LICENSE).
