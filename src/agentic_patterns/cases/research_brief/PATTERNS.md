# Research brief

**Job.** Answer a fixed list of questions about a topic from a document store,
such as filings or a data room. **Output.** A sourced write-up, one section per
question, with the gaps stated.

**Closest real system.** Anthropic's multi-agent research system (S1).

## Stages

| Stage | Kind | Contract in, out | Notes |
| --- | --- | --- | --- |
| `retrieve` | code | `BriefRequest` to `Bundle` | Top-k search once per question, not once per topic. |
| `analyse` | model | `Bundle` to `Analysed` | Findings with exact quotes and a question id. |
| `coverage` | code | `Analysed` to `ComposeInput` | A question with no finding becomes a stated gap. |
| `compose` | model in a code loop | `ComposeInput` to `ValidatedBrief` | Up to 3 drafts. Each draft must carry every finding. |

## End states

- `completed`: a `ValidatedBrief` with citations and gaps.
- `escalated`: `NO_SOURCES`, `QUOTE_NOT_FOUND` or `GROUNDING_FAILED`.

## Patterns used

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P7 Exact quote spans | `core/reflect.py` before the loop | A paraphrase is not evidence. |
| P8 Dropped-finding check | `core/reflect.py` | A retry can drop a finding to pass. |
| P9 Coverage check | `decide.coverage` | Turns "nothing found" into a stated gap. |
| P21 Capped reflection loop | `ReflectStage` | Write-ups improve with feedback. The cap ends in an escalation. |
| P22 Top-k retrieval | `decide.retrieve` | The corpus is open, so search is right here. |

## What S1 adds that this skeleton leaves out

- A lead agent that plans and starts parallel workers. Add it when questions
  are many and independent. S1 reports about 15 times the tokens of a chat, so
  it pays only for parallel, high-value work.
- Explicit effort rules in the lead prompt. Early versions started 50 workers
  for simple questions.
- An eval set of about 20 queries, scored by one LLM judge call with a rubric
  (accuracy, citations, completeness, source quality, tool use). Put it in
  `tests/evals/` once a real model is wired in.

## Next steps

1. Replace `TopK` with a real vector store behind the same `select` method.
2. Add a judge to `ReflectStage` that checks each section against its quotes.
   Keep the code checks first: they are cheap and repeatable.
