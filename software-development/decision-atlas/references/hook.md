# The hooks

Decisions live only in ADRs, so the hook is how Claude sees them while editing; a rule in the agent guide alone can be skipped mid-task. The lookup hook makes it automatic: before every Edit, Write or MultiEdit, Claude Code runs `adr_lookup.py --hook`, which matches the file against the "By area" table and adds the ADR list to Claude's context, with the reminder to write no comments. It reminds **once per area per session**, so a run of edits in one feature stays quiet. It never blocks an edit, and does nothing when the project has no index or the file has no area.

Add it to the project's `.claude/settings.json` (shared with the team) or `.claude/settings.local.json` (only you). Merge it into any `hooks` block already there, do not replace it.

When the skill is in the project (`.claude/skills/decision-atlas/`):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/skills/decision-atlas/scripts/adr_lookup.py\" --hook",
            "timeout": 10
          }
        ]
      }
    ],
    "SessionStart": [
      {
        "matcher": "compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/skills/decision-atlas/scripts/adr_lookup.py\" --reset",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

The `SessionStart` hook with the `compact` matcher runs after a long session's context is summarised. It forgets which areas were shown, so the next edit in each area brings its ADRs back instead of relying on a summary.

When the skill is installed for all projects (`~/.claude/skills/decision-atlas/`), use `python3 \"$HOME/.claude/skills/decision-atlas/scripts/adr_lookup.py\" --hook` (and `--reset`) as the commands. Only do that in a personal settings file: a teammate without the skill would get a failing command.

Subagents run the same hooks, so they get the reminder too.

## Check it

```sh
echo '{"session_id":"test","tool_input":{"file_path":"'"$PWD"'/src/features/checkout/CartPage.tsx"}}' \
  | CLAUDE_PROJECT_DIR="$PWD" python3 .claude/skills/decision-atlas/scripts/adr_lookup.py --hook
```

It prints one JSON line with `additionalContext` the first time and nothing the second time (same session id). The seen areas are kept in the system temp folder as `decision-atlas-<session>.json`; delete it to see the reminder again.
