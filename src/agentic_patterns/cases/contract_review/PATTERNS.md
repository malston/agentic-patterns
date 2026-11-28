# Contract review

**Job.** Check each clause of a contract against a playbook. **Output.** One
decision per clause (`verified`, `needs_review` or `issue_found`), redlines for
the issues, and a scope note.

**Closest real system.** Harvey's verification work (S6).

## Stages

| Stage | Kind | Contract in, out | Notes |
| --- | --- | --- | --- |
| `split` | code | `ContractRequest` to `Clauses` | Parsing, not search. Every clause is read. |
| `tag` | model | `Clauses` to `Tagged` | Clause type and term per clause, with an exact quote. No judgment. |
| `review` | code | `Tagged` to `Reviewed` | The playbook decides. A value it does not list is a judgment call. |
| `redline` | model | `Reviewed` to `Reviewed` | Drafts wording for `issue_found` clauses only. |

## End states

- `completed`: `Reviewed` with a `DecisionSet` and a `scope_note`.
- `escalated`: `NO_CLAUSES`, `QUOTE_NOT_FOUND` or `REDLINE_OUT_OF_SCOPE`.

## Patterns used

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P2 Code-only decision | `decide.review` | The accept, flag or redline call is fixed and auditable. |
| P11 Scope note | `decide.review` | S6 lists what the agent did not read. A citation cannot show a clause nobody tagged. |
| P14 Playbook in config | `policy.toml` | The playbook belongs to the legal team. |
| P22 Closed-set input | `decide.split` | Top-k could drop the one clause that matters. |
| P28 Model drafts, code owns scope | `decide.attach_redlines` | The model cannot change a status or redline a clean clause. |

S6 splits checks into "has a right answer" and "judgment call". Here that is
the accept and redline lists versus everything else. Only the first kind may
close without a person.

## Next steps

1. Mark judgment-call clauses so reviewers see them first.
2. Show redlines as tracked changes the reviewer accepts or rejects, as S6 does.
3. Build lawyer-written answer keys and test that checks catch real errors
   without flagging what is already right.
