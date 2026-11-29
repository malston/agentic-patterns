# Support answer

**Job.** Reply to a customer message from help articles, or hand it to a
person. **Output.** A grounded reply with the route that produced it, or an
escalation that names the guideline that fired.

**Closest real system.** Fin's escalation router (S5).

## Stages

| Stage | Kind | Contract in, out | Notes |
| --- | --- | --- | --- |
| `route` | cascade | `Ticket` to `Routed` | A cheap classifier first. The model only when the cheap score is under the cut-off. |
| `behaviour_rules` | code | `Routed` to `Routed` | Never offer a person twice in a row. No escalation or offer of a person on turn 1 unless the guideline has `first_turn_ok`. |
| `retrieve` | code | `Routed` to `Bundle` | Top-k over help articles. |
| `analyse` | model | `Bundle` to `Analysed` | Findings with exact quotes from the articles. |
| `to_compose` | code | `Analysed` to `ComposeInput` | Carries the action and guideline id to the result. |
| `compose` | model in a code loop | `ComposeInput` to `ValidatedBrief` | A banned-phrase check runs inside the loop. |

## End states

- `completed`: a reply, with `action` (`answer` or `offer_human`), `guideline_id`
  and `route_path` (`cheap` or `costly`) in `context`.
- `escalated`: `GUIDELINE_<id>`, `NO_ARTICLE` or `GROUNDING_FAILED`.

## Patterns used

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P4 Escalation end state | `decide.behaviour_rules` | Handing off is a normal result, with the guideline as the reason. |
| P13 Hard rules outside the model | `decide.behaviour_rules` | S5's rules hold whatever router picked the action. |
| P14 Policy file | `policy.toml` | Guidelines and banned phrases belong to the business. |
| P18 Cheap path first | `RouteStage`, `core/cascade.py` | S5 sends about 90% of traffic to a small encoder. |
| P21 Capped loop with a policy check | `ReflectStage` judge | A promise the policy does not allow, such as a refund, never ships. |

## Next steps

1. Replace `cheap_route` with a small trained classifier. S5 uses one encoder
   with three heads: action, reason and which guideline fired.
2. Pick `cheap_cutoff` with `core.cascade.pick_cutoff` on labelled tickets.
3. Test out-of-distribution messages and study where a new router disagrees
   with the old one, as S5 does.
