# agentic-patterns

Skeletons for agentic solutions to seven common jobs. They share one core.
Each skeleton runs offline with a fake model, has tests, and documents the
patterns it uses and the real systems they come from.

```text
src/agentic_patterns/
  core/      contracts, stage types, runner, checks, retrieval, cascade, policy
  cases/
    research_brief/       sourced write-up from a document store
    support_answer/       grounded reply or hand-off to a person
    incident_summary/     timeline from logs in a time window
    contract_review/      one decision per clause against a playbook
    fraud_check/          release or investigate a flagged payment
    document_extraction/  fields from an intake form, with review routing
    expense_approval/     approve or reject against the customer's policy
```

Start with [PATTERNS.md](PATTERNS.md). It lists every pattern, which case uses
it, and the sources. Each case folder has its own `PATTERNS.md` with its
stages, end states and next steps.

## Two kinds of job

The cases sit on a line between two kinds of job.

- **Write-up jobs** (research brief, support answer, incident summary) end in
  prose. The model writes. Code checks that every claim quotes its source and
  that nothing was dropped. A capped retry loop helps.
- **Decision jobs** (contract review, fraud check, document extraction, expense
  approval) end in accept, flag or review. The model reads and extracts. Code
  compares, scores and routes. A retry loop hurts here, because a model can
  pass a retry by dropping the claim that failed.

Every job has a third end state: an escalation to a person, with a reason code.

## Where the core comes from

The core is built on [agent-pipeline](https://github.com/malston/agent-pipeline):
typed contracts on every edge, code translators, tool grants and fail-loudly
checks. It adds the changes in
[agent-pipeline#31](https://github.com/malston/agent-pipeline/issues/31):

| Change in #31 | Here |
| --- | --- |
| Code-only stage type | `core/stages.py` `CodeStage` |
| Review outcome | `core/contracts.py` `Escalation`, raised as `core/stages.py` `Escalate` |
| Disagreement field | `AnalysisReport.conflicts` |
| Dropped-finding check | `core/checks.py` `dropped_findings`, run inside `core/reflect.py` |
| Code-computed confidence | `core/confidence.py`. `Finding` has no `confidence` field. |
| Quote spans | `Finding.quotes`, checked by `core/checks.py` `bad_quotes` |
| Other retrieval modes | `core/retrieval.py` `ClosedSet`, `TimeWindow` |
| Escalate after the retry cap | `core/reflect.py` raises `GROUNDING_FAILED` as an escalation |

See [docs/decisions.md](docs/decisions.md) for what was changed from
agent-pipeline and why.

## Run

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest -q
uv run python -m agentic_patterns.cases.fraud_check   # any case name
```

## Add a real model

Every model call goes through `core/model.py` `ModelClient.structured(stage,
prompt, schema)`. Write a client that wraps a provider SDK's structured
output and pass it to a case's `build()` in place of `FakeModel`. Code stages
never receive a client, and each case has a test that its `decide.py` imports
none.

## Status

Skeletons. The prompts are first drafts, the policy numbers are placeholders,
and the cheap routers are keyword stand-ins. Each case's `PATTERNS.md` lists
what to build next.
