# Sorting comments

Every comment in a batch ends up in one list of `plans/<batch>.json`: **move** or **delete**, and very rarely **keep**. The scan's tags (`rule`, `reason`, `who`, `ref`, `date`, `restates`, `todo`) are hints, not answers.

## Move: it says something the code does not

Its knowledge becomes one short line in an area's ADR (in `adrs[].decisions`, with the comment's id in `from`), and the comment is deleted. Rewrite it as a plain statement about the area, not about a line of code, so it stays true when the code moves.

| Comment | Line in the ADR | Which area |
|---|---|---|
| `Brand colour only on primary buttons, never on text.` | The brand colour is only on primary buttons, never on text. | All UI |
| `Guests can check out; the account is offered after payment.` | A guest can check out; the account is offered after payment. | Checkout |
| `Prices come from the server, never the client.` | Prices come from the server, never the client. | Checkout |
| `86400: tokens expire daily.` | Session tokens expire after one day (86,400 s). | Its area |
| `Reverse order, so removing by index stays valid.` | Rows are removed in reverse order so the indices stay valid. | Its area |
| `Safari 16: the dialog loses focus without this delay.` | In Safari 16 the dialog loses focus unless focusing waits one frame. | Its area |
| `Uses 31 December, so the test crosses a year.` (a test) | The date tests use 31 December so they cross a year boundary. | Its tests' area |
| `Money in integer cents everywhere.` (seen in 14 files) | Money is stored and sent in integer cents. | Project, once |

- **Which area:** the widest area the knowledge is true for. A rule seen in many features goes to the wide area (All UI, Project) once, not to each feature. Everything else goes to the comment's own area.
- **One line per piece of knowledge.** Several comments saying the same thing: one line, every id in `from`.
- **Who and when:** keep a date and who decided from the comment: `(owner, 2025-01-20)`.
- **An existing ADR already says it:** add nothing; put the id in `move` and in that ADR's `from`, so the comment goes.

## Delete: nothing worth keeping

- Repeats the name or the code: `/// The title.`, `// increment i`, `// return the result`.
- History: `// changed on Tuesday`, `// was 3 before`, commented-out code. Git has it.
- Pointers alone: `// see ADR 12`, `// see CONTRIBUTING.md`.
- Section markers that only label code (`// MARK: - Body`, `# region Helpers`, `// ---- utils ----`), unless the project's tooling needs them (then keep).
- TODOs: an open one becomes a line in the project's task list (issue tracker, backlog, roadmap file) and the comment is deleted; list it in `questions` if there is no task list. A done one is deleted.

## Keep: a tool reads it

Licence headers, lint and compiler directives (`swiftlint:`, `eslint-disable`, `# noqa`, `# type:`, `//go:build`, `#pragma`), generated-file markers, and comments a build step parses (a doc generator for a published library's public API, schema or OpenAPI annotations). The scan skips most of these. Keep is rare: say in `questions` why each one stays.

## Questions for the user

- Two comments disagree: list both, don't pick.
- A comment contradicts an existing ADR: the ADR wins unless the user says otherwise; list it.
- Knowledge you cannot place in an area: list it with your best guess.
