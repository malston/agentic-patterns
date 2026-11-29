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

## D7. Temporal as the runtime

**Date.** 2026-11-28.
**Choice.** Temporal is the target runtime. `core/temporal/` runs any case
pipeline as one workflow, `CaseWorkflow`. Each stage runs as an activity. An
`Escalation`, or a result whose outcome is listed in `confirm_outcomes`, becomes
a durable wait for a `review` signal, with a timeout from the case's policy.
The plain runner in `core/pipeline.py` stays for unit tests and `python -m`
demos. D2 still holds for those.
**Why.** Four of the seven cases end in a person's decision. Temporal makes
that wait a first-class step that can last days at no compute cost. The
workflow is ordinary code, so `decide.py` does not change. Lock-in is low: the
server is open source and the activities are plain Python. The comparison is
in the "Runtime options for agentic-patterns" doc.
**Options not taken.** LangGraph (runner-up; its human pause re-runs the whole
node on resume). Amazon Bedrock AgentCore (hosting only, no human-review step;
it can still host the workers). Claude Managed Agents, OpenAI Agents SDK,
Google ADK and CrewAI crews (the model drives the loop, which fights the
decision cases).
**Cost.** Workflow code must be deterministic. Local runs need a Temporal dev
server. Code stages also run as activities, which costs one Temporal action
each; move them into the workflow later if action count matters.
**First case.** `expense_approval`. In suggest mode every approval waits for a
person to confirm it.
