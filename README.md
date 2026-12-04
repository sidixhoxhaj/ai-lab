# Skills

Skills for [Claude Code](https://claude.com/claude-code), grouped by category. Each skill is one folder inside its category.

## Categories

| Category | Folder | Skills |
|---|---|---|
| Mobile Development | `mobile-development/` | [screens-map](mobile-development/screens-map/) |

## The skills

- **[screens-map](mobile-development/screens-map/)** (Mobile Development): screenshots every screen of an app, in light and dark and on several OS versions, and builds a clickable screen-flow page: one lane per area, arrows for what opens what, all screenshots of a screen side by side, and the components each screen is built from. Works for iOS, Android, web, Flutter and React Native.

## Install

Copy a skill's folder into `~/.claude/skills/` (for all your projects) or into a project's `.claude/skills/` (for that project only):

```sh
git clone https://github.com/sidixhoxhaj/skills.git
cp -R skills/mobile-development/screens-map ~/.claude/skills/
```

Then ask Claude Code for it in plain words, for example "map every screen of this app", or paste the skill's [start prompt](mobile-development/screens-map/README.md#start-prompt).

## Licence

MIT. See [LICENSE](LICENSE).
