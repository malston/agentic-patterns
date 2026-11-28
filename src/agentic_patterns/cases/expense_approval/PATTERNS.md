# Expense approval

**Job.** Approve or reject an expense against the customer's own policy.
**Output.** A decision that cites a policy section, or a hand-off to a person.

**Closest real system.** Ramp's policy agent (S4, a third-party summary).

## Stages

| Stage | Kind | Contract in, out | Notes |
| --- | --- | --- | --- |
| `hard_rules` | code | `Expense` to `RuleChecked` | Blocklist, category limit, receipt rule. |
| `judge` | model, only if no hard rule fired | `RuleChecked` to `Judged` | Approve, reject or unsure, with a section and quotes. |
| `route` | code | `Judged` to `DecisionSet` | Checks quotes and section, then applies the autonomy setting. |

## End states

- `completed`: `reject`, `approve_suggested` (suggest mode) or `approve` (auto mode).
- `escalated`: `AGENT_UNSURE`, `UNKNOWN_SECTION`, `REVIEW_OVER_LIMIT` or `QUOTE_NOT_FOUND`.

## Patterns used

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P13 Hard rules outside the model | `decide.hard_rules` | S4: the LLM cannot override dollar limits or blocklists. |
| P5 Unsure is valid | `AGENT_UNSURE` | S4 falls back to the old human process and records why. |
| P25 Categories, not numbers | `Judgement.outcome` | S4 saw verbal confidence cluster at 70 to 80% whatever the truth. |
| P6 Earned autonomy | `autonomy`, `review_over` | S4 rolled out from suggestion mode to subsets to full autonomy, as a customer setting. |
| P18 Cheap path first | `ModelStage.when` | A hard-rule reject needs no model call. |

## On Temporal

`temporal.py` runs this case as a `CaseWorkflow` (decision D7). In suggest
mode an `approve_suggested` result waits for a person's `review` signal. Every
escalation waits the same way. A hard-rule reject completes at once. A run
nobody reviews ends as `review_timed_out` after `review_timeout_hours`.

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P29 Durable human wait | `core/temporal/workflow.py` | Suggest mode means a person confirms every approval. The run must survive the wait. |

## Next steps

1. Build a golden dataset. S4 notes finance teams approve more than policy
   allows, so user actions are not ground truth.
2. Track agreement between `approve_suggested` and the person's final call.
   Move a customer to `auto` only when that rate earns it.
