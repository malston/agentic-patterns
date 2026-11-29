# Document extraction with review

**Job.** Pull required fields from an intake form, such as a first notice of
loss, and decide which fields a person must check. **Output.** One decision per
field and a review order.

**Closest real systems.** Microsoft Content Understanding (S2) and Extend's
Review Agent (S3). AIG's underwriting story (S7) and model cascades (S8) add
the human-owns-it and cut-off lessons.

## Stages

| Stage | Kind | Contract in, out | Notes |
| --- | --- | --- | --- |
| `classify` | code | `Document` to `Classified` | Form type from keywords. Zero or two matches escalate. |
| `extract` | model | `Classified` to `Extracted` | Value plus the exact words, or empty. No guessing. |
| `critic` | model | `Extracted` to `Reviewed` | One pass over all fields: score 1 to 5 and named issues. |
| `score` | code | `Reviewed` to `ExtractionResult` | Span check, hard rule, critic score, per-field cut-off. |

## End states

- `completed`: per field, `accept` (auto mode), `accept_suggested` (prioritise
  mode), `review` or `review_empty`, plus `review_order`.
- `escalated`: `UNKNOWN_FORM`.

## Patterns used

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P12 Code-computed confidence | `decide.score` | S2 trains a separate scorer. It does not ask the LLM how sure it is. |
| P13 Hard rules win | field `pattern` | S3: a broken critical rule drops the score to 1. |
| P15 Per-field cut-offs | `[fields.*].cutoff` | S2 sets a cut-off per field. A policy number and a free-text loss type should not share one. |
| P16 Empty route | `review_empty` | S2 found the score could not tell "no value" from "missed value". |
| P17 Review priority | `review_order`, `mode = "prioritise"` | S2's insurer still checked every field. The score only set the order. |
| P19 One critic pass | `critic` | S3 chose one pass because a per-field loop costs too much. |
| P6 Earned autonomy | `mode` | S7 keeps the underwriter on every decision. Start in prioritise mode. |

## Next steps

1. Replace the hand-set cut-offs with `core.cascade.pick_cutoff` on labelled
   fields. A field with no usable signal stays in review.
2. Track repeated ambiguity issues per field. S3 reads them as a schema that
   needs rewriting.
3. Tier the extractor (S8): a small model first, a larger one for fields under
   the cut-off.
