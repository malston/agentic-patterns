# Pattern catalog

Every case skeleton uses patterns from this list. IDs are stable: a new pattern takes the next free number. Each case's own
`PATTERNS.md` says which ones it uses and where in its code they live.

The patterns come from two places. The harness patterns (P1 to P3) come from
[agent-pipeline](https://github.com/malston/agent-pipeline). The rest come from
published write-ups by teams that run these jobs in production. Those
write-ups are listed under [Sources](#sources). Vendor case studies report wins
and skip failures, so treat their numbers as claims.

## Harness

| ID | Pattern | What it means here | Core code |
| --- | --- | --- | --- |
| P1 | Typed contracts on every edge | Each stage takes one Pydantic type and returns one. The pipeline checks both when it is built and at every step. A mismatch is a bug and raises. | `core/pipeline.py` |
| P2 | Code-only stages | Compare, score and route are plain code with a typed contract and no model. The result can be repeated and traced to the source words. | `core/stages.py` `CodeStage` |
| P3 | One seam for the model | Only `ModelStage` and `ReflectStage` call a model. Each case has a test that its `decide.py` imports no model client. | `core/seams.py` |

## Outcomes

| ID | Pattern | What it means here | Core code |
| --- | --- | --- | --- |
| P4 | Escalation is an end state | A run ends as a result or as an `Escalation` with a stable reason code and the evidence. It is written out like a result. Only bugs raise. | `core/contracts.py` `Escalation`, `core/stages.py` `Escalate` |
| P5 | "Unsure" is a valid answer | A model may answer unsure. That routes to a person with the reason. It is not an error. | expense |
| P29 | Durable human wait | An escalation, or a result a person must confirm, pauses the run until a `review` signal arrives or a timeout passes. The wait survives restarts. | `core/temporal/workflow.py` |
| P6 | Earned autonomy | The customer sets how much the agent may close alone. Start in suggest mode, where a person confirms every approval. | expense, extraction |

## Evidence

| ID | Pattern | What it means here | Core code |
| --- | --- | --- | --- |
| P7 | Exact quote spans | Every finding quotes the words it rests on. Code checks the quote by substring match before any model judge sees it. | `core/checks.py` `bad_quotes` |
| P8 | Dropped-finding check | Code fails any finding that no section of the write-up carries. A finding dropped on a retry otherwise leaves no trace. | `core/checks.py` `dropped_findings` |
| P9 | Coverage check | A request can carry a question list. A question with no finding becomes a stated gap, not a silent omission. | `core/checks.py` `uncovered_questions` |
| P10 | Conflicts recorded, not resolved | `AnalysisReport.conflicts` holds pairs of findings that disagree, with a kind (soft or hard). The composer shows them. It does not pick a winner. | `core/contracts.py` `Conflict` |
| P11 | Scope note | The result lists what the run did not read or tag, so a reviewer can see the edges of the check. | contract review |

## Confidence and routing

| ID | Pattern | What it means here | Core code |
| --- | --- | --- | --- |
| P12 | Code-computed confidence | No model reports its own confidence. Code computes it from source count, agreement, quote checks and rules. | `core/confidence.py` |
| P13 | Hard rules outside the model | Limits, blocklists and format rules run in code and the model cannot override them. A broken hard rule drops a score to the floor. | expense, extraction |
| P14 | Owner-edited policy file | Thresholds, weights, rules and the playbook live in `policy.toml` next to each case, not in code. | `core/policy.py` |
| P15 | Per-field cut-offs from labelled data | Each field gets its own cut-off, picked from labelled runs to meet an error target with the fewest reviews. | `core/cascade.py` `pick_cutoff` |
| P16 | Separate route for empty | "No value on the form" and "missed by the extractor" look the same to a score, so empty gets its own route. | extraction |
| P17 | Review priority | Where a person checks everything anyway, the score sets the order, lowest first. | extraction |

## Cost

| ID | Pattern | What it means here | Core code |
| --- | --- | --- | --- |
| P18 | Cheap path first | Run cheap code or a small model on every item. Call the costly model only on the few that need it. | `core/cascade.py`, `ModelStage.when` |
| P19 | One critic pass | One review pass over all extracted fields, not a per-field agent loop. It scores and names issues. | extraction |
| P20 | Plan-Execute only where the model picks tools | Keep the plan guardrail for tool-using stages. Let code build the plan everywhere else. | `core/plan.py` |

## Write-up jobs

| ID | Pattern | What it means here | Core code |
| --- | --- | --- | --- |
| P21 | Capped reflection loop | Compose, check, feed problems back, up to 3 times. After the cap, escalate instead of raise. Use it for write-ups only: on a decision, a composer can pass by dropping the claim that failed. | `core/reflect.py` |
| P22 | Retrieval mode fits the input | Top-k for an open corpus. Closed set when every item must be read. Time window for logs. | `core/retrieval.py` |
| P23 | Code-built ordering | A timeline is ordered by source timestamps in code, not by the order the model wrote. | incident |

## Hostile input

| ID | Pattern | What it means here | Core code |
| --- | --- | --- | --- |
| P24 | Agreement is a signal, not proof | Input may be forged. A consistent story can lower risk only a little, and never below a block line. | fraud |
| P25 | Model makes features, code decides | The model reads messy evidence into categories. A scorer turns them into a route. The model never decides. | fraud, expense |
| P26 | Later signal moves a tier | An independent signal that arrives later, such as an issuer approval, can move a mid-risk case. It cannot move a high-risk one. | fraud |
| P27 | Replay before a threshold change | Record features with each case. Replay past labelled cases through the scoring code before changing a number. | fraud `replay.py` |
| P28 | Model drafts, code owns scope | A model may draft wording for items code flagged. Output for any other item escalates. | contract review |

## Which case uses which pattern

| Case | Output | Patterns |
| --- | --- | --- |
| [research_brief](src/agentic_patterns/cases/research_brief/) | Sourced write-up | P1 P2 P3 P4 P7 P8 P9 P21 P22 |
| [support_answer](src/agentic_patterns/cases/support_answer/) | Draft reply or escalation | P1 P2 P3 P4 P7 P8 P13 P14 P18 P21 P22 |
| [incident_summary](src/agentic_patterns/cases/incident_summary/) | Timeline write-up | P1 P2 P3 P4 P7 P8 P10 P21 P22 P23 |
| [contract_review](src/agentic_patterns/cases/contract_review/) | One decision per clause | P1 P2 P3 P4 P7 P11 P14 P22 P28 |
| [fraud_check](src/agentic_patterns/cases/fraud_check/) | Release or investigate | P1 P2 P3 P4 P7 P12 P14 P18 P24 P25 P26 P27 |
| [document_extraction](src/agentic_patterns/cases/document_extraction/) | One decision per field | P1 P2 P3 P4 P6 P7 P12 P13 P14 P15 P16 P17 P19 |
| [expense_approval](src/agentic_patterns/cases/expense_approval/) | Approve, reject or review | P1 P2 P3 P4 P5 P6 P29 P7 P13 P14 P18 P25 |

## Sources

All pages were opened on 2026-11-26.

- S1. [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system), Anthropic Engineering.
- S2. [Confidence, grounding and human-in-the-loop in Content Understanding](https://devblogs.microsoft.com/foundry/content-understanding-confidence-grounding-hitl/), Microsoft Foundry blog, 2026-10-14.
- S3. [Introducing Review Agent](https://www.extend.ai/resources/introducing-review-agent-re-gaining-confidence-in-confidence-scores), Extend, 2026-01-13.
- S4. [Building trustworthy AI agents for automated expense management](https://zenml.io/llmops-database/building-trustworthy-ai-agents-for-automated-expense-management), ZenML LLMOps database summary of Ramp's post. Ramp's own page did not load.
- S5. [To escalate or not to escalate](https://fin.ai/research/to-escalate-or-not-to-escalate-that-is-the-question/), Fin (Intercom) research, 2025-09-11.
- S6. [Proof, not just trust: how Harvey is building reviews and verification](https://www.harvey.ai/blog/how-harvey-is-building-reviews-and-verification), Harvey, 2026-11-19.
- S7. [AIG case study](https://claude.com/customers/aig-case-study), Claude customer stories.
- S8. [Cut classification costs with a model cascade](https://hamel.dev/notes/llm/ai-product-engineering/evals-model-cascades.html), Hamel Husain, 2026-07-30.
- S9. [Combining generative AI and predictive modelling to fight financial crime](https://monzo.com/blog/combining-generative-ai-and-predictive-modelling-to-fight-financial-crime), Monzo, 2026-07-27.
- S10. [How we built it: Stripe Radar](https://stripe.dev/blog/how-we-built-it-stripe-radar), Stripe, 2023-03-29.
- S11. [Using AI to create dynamic, risk-based Radar rules](https://stripe.com/blog/using-ai-dynamic-radar-rules), Stripe, 2025-03-27.
- S12. [Inscribe case study](https://claude.com/customers/inscribe), Claude customer stories.
- S13. [How AI agents transform AML investigations in Dataiku](https://www.dataiku.com/stories/blog/how-ai-agents-transform-aml-investigations-in-dataiku), Dataiku, 2025-05-01.
