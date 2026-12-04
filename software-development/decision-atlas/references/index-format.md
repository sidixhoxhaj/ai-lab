# The "By area" table

It sits in the ADR README (`docs/adr/README.md` or the like), under a heading that reads exactly `## By area` (`###` and `####` work too). `adr_lookup.py` reads the first Markdown table under that heading and stops at the next heading.

| Column | Content |
|---|---|
| Area | The area's name. The hook reminds once per area per session. |
| Paths | One or more globs from the project root, separated by commas or spaces, in backticks or not. `**` crosses folders, `*` stays in one folder, `{a,b}` is either. |
| ADR | The area's one ADR number. (The script accepts several numbers, for a project still moving to one ADR per area.) |
| Note | Optional. One short line shown with the area: the rule people break most. |

A file matches its narrow area and every wide area that covers it, and gets all their ADRs. Order rows from the most specific to the widest, so the output reads in that order. `comment_scan.py table` prints the rows from `areas.json`.

## Example (a mobile app)

```markdown
| Area | Paths | ADR | Note |
|---|---|---|---|
| Cart | `app/src/main/java/com/example/shop/cart/**` | 0007 | The cart is saved after every change |
| Payments | `app/src/main/java/com/example/shop/payments/**` | 0008 | Retries at most three times |
| Widgets | `widgets/**` | 0011 | No prices on the lock screen |
| All UI | `app/src/main/java/com/example/shop/**/ui/**`, `design/**` | 0002 | Platform controls first |
| Project | `**` | 0001 | No new dependencies without a decision |
```

## Example (a web app with a back end)

```markdown
| Area | Paths | ADR | Note |
|---|---|---|---|
| Checkout | `web/src/features/checkout/**`, `services/orders/**` | 0031 | Prices come from the server |
| All UI | `web/src/**/components/**`, `web/src/styles/**` | 0002 | Platform controls first |
| Billing | `services/billing/**` | 0032 | Money in integer cents |
| Public API | `services/*/api/**`, `openapi/**` | 0021 | Versioned by URL |
| Database | `**/migrations/**`, `services/*/db/**` | 0015 | Migrations are forward-only |
| Project | `**` | 0001 | |
```

## Output of a lookup

```
$ python3 adr_lookup.py web/src/features/checkout/CartPage.tsx
web/src/features/checkout/CartPage.tsx
  area: Checkout (Prices come from the server)
    docs/adr/0031-area-checkout.md: 0031. Area: Checkout [accepted]
  area: All UI (Platform controls first)
    docs/adr/0002-area-ui.md: 0002. Area: All UI [accepted]
  area: Project
    docs/adr/0001-area-project.md: 0001. Area: Project [accepted]
```

The title is the ADR's first `# ` heading; the status is its first `Status:` line.

## `--check`

Lists, and exits 1 when any exist:
- **not mapped**: an ADR file whose status is not superseded, folded into another, deprecated, rejected or withdrawn, and which no area lists.
- **missing file**: an area lists a number with no ADR file.
- **matches nothing**: a path glob that matches no file (a renamed or deleted folder).
