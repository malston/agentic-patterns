# Decisions

Each entry records one design choice. To change a choice, add a new entry
that supersedes the old one. Do not edit old entries.

## D1. One repo with a shared core

**Date.** 2026-11-28.
**Choice.** One repo, with `core/` and one folder per case.
**Why.** Every case needs the same contracts, stage types and checks. Seven
repos would hold seven copies of the core, and the copies would drift.
**Cost.** A case cannot pin an older core. Split a case out if it needs to.

## D2. A plain runner in place of LangGraph

**Date.** 2026-11-28.
**Choice.** `core/pipeline.py` runs stages in order in plain Python.
**Why.** Every case here is a straight line. Branches that skip the model are
handled inside a stage (`ModelStage.when`). The skeletons need one dependency
(Pydantic) and run offline.
**Cost.** No checkpoints and no graph view. agent-pipeline's LangGraph wiring
is the model to follow when a case needs them.

## D3. Escalation is a result, not an exception

**Date.** 2026-11-28.
**Choice.** A stage raises `Escalate`. The runner turns it into an
`Escalation` result with the stage name, a reason code and evidence. Any other
exception is a bug and propagates.
**Why.** agent-pipeline ends in a brief or a raised `GuardrailViolation`.
Decision jobs need "hand to a person" as a normal outcome (agent-pipeline#31).

## D4. No model-reported confidence

**Date.** 2026-11-28.
**Choice.** `Finding` has no `confidence` field. Confidence is computed in code.
**Why.** agent-pipeline's `Finding.confidence` was set by the model and never
read. Several sources report model self-scores are poorly calibrated (S2, S4, S9
in PATTERNS.md).

## D5. The reflection loop is for write-ups only

**Date.** 2026-11-28.
**Choice.** `ReflectStage` is used by the three write-up cases. Decision cases
escalate on the first failed check.
**Why.** A composer can pass a retry by dropping the claim that failed. The
dropped-finding check closes that gap for write-ups. For decisions, a retry
adds risk and no value.

## D6. Plan-Execute kept only for tool-using stages

**Date.** 2026-11-28.
**Choice.** `core/plan.py` keeps agent-pipeline's plan guardrail. No case uses
it yet, because no stage picks its own tools.
**Why.** In agent-pipeline only the retriever plans for real. The other plans
are one step or built by code.
