# AI Lab

Skills, agents and MCP servers for [Claude Code](https://claude.com/claude-code) and other coding agents, by Sidi Xhoxhaj.

## Layout

| Folder | What's in it |
|---|---|
| `skills/` | One folder per skill, each with a `SKILL.md` and its reference files |
| `agents/` | One folder per agent (none yet) |
| `mcp/` | One package per MCP server (none yet) |

Every `SKILL.md` starts with frontmatter: `name`, `description`, `type` (`skill`, `agent` or `mcp`) and `category`.

## Skills

- **[screens-map](skills/screens-map/)** (Mobile Development): screenshots every screen of an app, in light and dark and on several OS versions, and builds a clickable screen-flow page: one lane per area, arrows for what opens what, all screenshots of a screen side by side, and the components each screen is built from. Works for iOS, Android, web, Flutter and React Native.
- **[decision-atlas](skills/decision-atlas/)** (Software Development): for any codebase. Moves everything written in code comments into architecture decision records (ADRs), one ADR per area of the code, and keeps the code free of comments from then on. Proposes the areas from the repo's layout for you to accept, sorts the comments area by area, and after you accept writes the ADRs, deletes the comments, builds a "By area" index, adds a hook so Claude reads a file's ADRs before every edit, and writes the no-comments rule into CLAUDE.md or AGENTS.md. [Start prompt](skills/decision-atlas/README.md#start-prompt).

## Install

All skills:

```sh
npx skills add sidixhoxhaj/ai-lab
```

One skill:

```sh
npx skills add sidixhoxhaj/ai-lab --skill screens-map
```

Or copy a skill's folder by hand into `~/.claude/skills/` (all your projects) or a project's `.claude/skills/` (that project only):

```sh
git clone https://github.com/sidixhoxhaj/ai-lab.git
cp -R ai-lab/skills/screens-map ~/.claude/skills/
```

Then ask Claude Code for it in plain words, for example "map every screen of this app", or paste the skill's [start prompt](skills/screens-map/README.md#start-prompt).

## Licence

MIT. See [LICENSE](LICENSE).
