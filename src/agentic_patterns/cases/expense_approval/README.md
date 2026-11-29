# Expense approval

Approves or rejects one expense against the customer's own policy. The result
is a decision that cites a policy section, or a hand-off to a person.

![Expense approval: hard rules in code, one model judgement, and code decides the route using the customer's autonomy setting](pipeline.svg#gh-light-mode-only)
![Expense approval: hard rules in code, one model judgement, and code decides the route using the customer's autonomy setting](pipeline-dark.svg#gh-dark-mode-only)

## How it works

1. **Hard rules** (`decide.hard_rules`, code). A blocklisted vendor, an amount
   over the category limit, or a missing receipt above the receipt line
   rejects the expense. The model is never called for these.
2. **Judge** (`judge`, model). The model reads the memo and receipt against
   the policy sections. It answers `approve`, `reject` or `unsure`, cites one
   section and quotes the words it relied on.
3. **Route** (`decide.route`, code). Code checks that every quote appears in
   the memo or receipt and that the cited section exists. Then the customer's
   `autonomy` setting decides the outcome:
   - `suggest`: an approval becomes `approve_suggested`, and a person confirms it.
   - `auto`: an approval at or under `review_over` lands as `approve`. Above it, a person decides.
4. **Escalate.** An unsure answer, a bad quote, an unknown section, an amount
   over the review line, or a model refusal goes to a person with a reason
   code. On Temporal the run waits for a `review` signal and times out after
   `review_timeout_hours`.

A failed model call is not an escalation. On Temporal a retryable error (rate
limit, overload, timeout) is retried, and any other error fails the run.

[PATTERNS.md](PATTERNS.md) lists the stages, end states and the patterns
behind each step.

## Run it

```bash
uv run python -m agentic_patterns.cases.expense_approval          # fake model
uv run python -m agentic_patterns.cases.expense_approval --real   # Claude; needs the anthropic extra
```

On Temporal:

```bash
temporal server start-dev                                                         # terminal 1
uv run python -m agentic_patterns.cases.expense_approval.temporal worker [--real] # terminal 2
uv run python -m agentic_patterns.cases.expense_approval.temporal start           # terminal 3
uv run python -m agentic_patterns.cases.expense_approval.temporal review e1 approve
```

## Policy

`policy.toml` is the customer's policy and their autonomy setting. It holds
the blocklist, the category limits, the receipt line, the review line, the
review timeout and the policy sections the model may cite. It ships with
`autonomy = "suggest"`, so every approval waits for a person.

## Files

| File | What it holds |
| --- | --- |
| `contracts.py` | The typed contracts between stages, and the model's `Judgement`. |
| `decide.py` | The code stages: hard rules and route. Imports no model client. |
| `pipeline.py` | The judge prompt and the three-stage pipeline. |
| `example.py` | Sample expenses and a fake model. |
| `temporal.py` | The Temporal worker, start and review commands. |
| `policy.toml` | The customer's policy. |

Tests: `tests/cases/test_expense_approval.py` and
`tests/temporal/test_expense_workflow.py`.

## Redraw the diagram

```bash
uv run python scripts/draw_expense_approval.py
```

Run it after changing a stage, a route or `policy.toml`. It reads the numbers
from the policy and writes both `pipeline.svg` and `pipeline-dark.svg`.
