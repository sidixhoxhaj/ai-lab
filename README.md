# Skills

Skills for [Claude Code](https://claude.com/claude-code), grouped by category. Each skill is one folder inside its category.

## Categories

| Category | Folder | Skills |
|---|---|---|
| Web Development | `web-development/` | |
| Backend & APIs | `backend-apis/` | |
| DevOps & Infrastructure | `devops-infrastructure/` | |
| Code Quality & Testing | `code-quality-testing/` | |
| AI/ML Development | `ai-ml-development/` | |
| Data Science | `data-science/` | |
| Content & Marketing | `content-marketing/` | |
| SEO & Growth | `seo-growth/` | |
| Design & UI/UX | `design-ui-ux/` | |
| Productivity | `productivity/` | |
| Document Creation | `document-creation/` | |
| Security | `security/` | |
| Database | `database/` | |
| Mobile Development | `mobile-development/` | [screens-map](mobile-development/screens-map/) |
| Agent Architecture | `agent-architecture/` | |

A category's folder is added with its first skill.

## The skills

- **[screens-map](mobile-development/screens-map/)** (Mobile Development): screenshots every screen of an app, in light and dark and on several OS versions, and builds a clickable screen-flow page: one lane per area, arrows for what opens what, all screenshots of a screen side by side, and the components each screen is built from. Works for iOS, Android, web, Flutter and React Native.

## Install

Copy a skill's folder into `~/.claude/skills/` (for all your projects) or into a project's `.claude/skills/` (for that project only):

```sh
git clone https://github.com/sidixhoxhaj/skills.git
cp -R skills/mobile-development/screens-map ~/.claude/skills/
```

Then ask Claude Code for it in plain words, for example "map every screen of this app".

## Licence

MIT. See [LICENSE](LICENSE).
