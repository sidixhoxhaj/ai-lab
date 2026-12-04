# The area ADR

One per area, named `NNNN-area-<name>.md`. The first line names the area and its main path, so tools can find it: `# 0007. Area: Checkout (`src/features/checkout`)`.

```markdown
# 0007. Area: Checkout (`src/features/checkout`)

Status: accepted 2025-03-14. Paths: `src/features/checkout/**`, `services/orders/**`. Kept up to date: a new line gets its date; a replaced line is struck through with what replaced it.

**What it is.** The cart, the checkout steps and the order service behind them.

## Decisions

- Prices come from the server, never from the client. (owner, 2025-01-20)
- A guest can check out without an account; the account is offered after payment. (product team, 2025-02-03)
- ~~Discount codes are checked in the browser.~~ Replaced 2025-03-01: the order service checks them.

## How it works

- The cart is saved after every change, so a reload or a crash loses nothing.
- Payment retries at most three times, 2 s apart, because the provider rate-limits faster retries.
- Rows are removed in reverse order so the indices stay valid.

## Builds on

- Wider areas: 0002 All UI, 0004 Public API, 0001 Project.
- Folded in: ADR 0012 (idempotency keys on payment calls).

## Not verified

- The retry timing against the provider's production limits.
```

- **Status:** accepted when the owner decided or approved it; proposed while it waits for testing or sits behind a flag.
- **Decisions** are choices someone made (and could have made otherwise). **How it works** is knowledge that was in comments: what a part does, why it is shaped so, what a number means, workarounds. Both are short lines, said once.
- **Who and when** on every decision a person made, so nobody undoes it as a stray choice.
- **Wider rules are not repeated**: list the wider areas under Builds on; the hook shows their ADRs too.
- **Only what the code or the people confirm.** A guess is left out or marked "not confirmed".
- The **Project** ADR holds the rules for the whole codebase (stack, supported versions, dependencies, licence, naming, error handling), and the old one-decision ADRs that govern everything.
