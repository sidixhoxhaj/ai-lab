# Skills

Skills for [Claude Code](https://claude.com/claude-code), grouped by category. Each skill is one folder inside its category.

## Categories

| Category | Folder | Skills |
|---|---|---|
| Mobile Development | `mobile-development/` | [screens-map](mobile-development/screens-map/) |
| Software Development | `software-development/` | [decision-atlas](software-development/decision-atlas/) |

## The skills

- **[screens-map](mobile-development/screens-map/)** (Mobile Development): screenshots every screen of an app, in light and dark and on several OS versions, and builds a clickable screen-flow page: one lane per area, arrows for what opens what, all screenshots of a screen side by side, and the components each screen is built from. Works for iOS, Android, web, Flutter and React Native.
- **[decision-atlas](software-development/decision-atlas/)** (Software Development): for any codebase. Moves everything written in code comments into architecture decision records (ADRs), one ADR per area of the code, and keeps the code free of comments from then on. Proposes the areas from the repo's layout for you to accept, sorts the comments area by area, and after you accept writes the ADRs, deletes the comments, builds a "By area" index, adds a hook so Claude reads a file's ADRs before every edit, and writes the no-comments rule into CLAUDE.md or AGENTS.md. [Start prompt](software-development/decision-atlas/README.md#start-prompt).

## Install

Copy a skill's folder into `~/.claude/skills/` (for all your projects) or into a project's `.claude/skills/` (for that project only):

```sh
git clone https://github.com/sidixhoxhaj/skills.git
cp -R skills/mobile-development/screens-map ~/.claude/skills/
```

Then ask Claude Code for it in plain words, for example "map every screen of this app", or paste the skill's [start prompt](mobile-development/screens-map/README.md#start-prompt).

## Licence

MIT. See [LICENSE](LICENSE).
