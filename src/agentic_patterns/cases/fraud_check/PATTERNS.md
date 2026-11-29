# Fraud check

**Job.** Decide whether a flagged payment is released or sent to an
investigator. **Output.** A release decision, or an `INVESTIGATE` escalation
with reason codes.

**Closest real systems.** Monzo's fraud agent (S9) and Stripe Radar (S10, S11).
S12 and S13 are thin on design and serve as warnings.

## Stages

| Stage | Kind | Contract in, out | Notes |
| --- | --- | --- | --- |
| `base_score` | code | `Payment` to `Scored` | Runs on every payment. Weighted signals from `policy.toml`. |
| `features` | model, only when held | `Scored` to `Featured` | Reads the customer's answers into categories. Never decides. |
| `route` | code | `Featured` to `DecisionSet` | Final score, block line, later signal, then release or investigate. |

`replay.py` re-runs recorded cases through the same release rule as `route` (`decide.assess`: quote check, final score, block line, later signal) with no model calls.

## End states

- `completed`: `release`, with the reasons.
- `escalated`: `INVESTIGATE` (the investigator queue) or `QUOTE_NOT_FOUND`.

## Patterns used

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P18 Cheap path first | `ModelStage.when` | S9 runs models on every payment and the LLM only on flagged ones. |
| P25 Model makes features, code decides | `StoryFeatures`, `decide.final_score` | S9: "we do not ask the LLM to decide whether a payment is fraudulent." |
| P12 Code-computed confidence | `decide.final_score` | S9 calls LLMs weak at calibrated numbers, so features are categories. |
| P24 Agreement is a signal | `max_story_discount`, block line | A forged story can be consistent. |
| P26 Later signal moves a tier | `issuer_approved` | S11: an issuer approval lets low-risk payments through. |
| P27 Replay | `replay.py` | S9 replays thousands of recent cases before each change. |
| P14 Private policy | `policy.toml` | S9 keeps thresholds private so attackers cannot learn them. |

## What this skeleton does not do

The base score is a hand-weighted sum. S9 and S10 use supervised models that
report calibrated probabilities, trained on labelled cases. Replace
`decide.base_score` and the story weights with trained models once labels
exist. Keep the route, the block line and the replay harness.

S12 reports a 30 minute to 90 second speed-up with no error rate. That is not
evidence that routing is safe. Measure caught, missed and false holds with
`replay` before trusting any change.
