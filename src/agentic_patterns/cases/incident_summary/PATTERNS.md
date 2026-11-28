# Incident summary

**Job.** Summarise what happened to one service in a time window, from logs,
alerts and tickets. **Output.** A timeline write-up with open questions kept
open.

**Closest real system.** None of the sources covers this job directly. The
patterns come from the harness and from the evidence patterns in S2 and S6.

## Stages

| Stage | Kind | Contract in, out | Notes |
| --- | --- | --- | --- |
| `retrieve` | code | `IncidentRequest` to `Bundle` | Time window and service filter, not meaning search. |
| `extract` | model | `Bundle` to `Analysed` | One finding per event, quoting the exact log text. |
| `find_conflicts` | code | `Analysed` to `Analysed` | Two different causes become a hard conflict. |
| `to_compose` | code | `Analysed` to `ComposeInput` | Builds the timeline from log timestamps. |
| `compose` | model in a code loop | `ComposeInput` to `ValidatedBrief` | Impact, Timeline and Open questions sections. |

## End states

- `completed`: a `ValidatedBrief` with `timeline` and `open_questions` in `context`.
- `escalated`: `NO_EVENTS`, `QUOTE_NOT_FOUND` or `GROUNDING_FAILED`.

## Patterns used

| Pattern | Where | Why it is here |
| --- | --- | --- |
| P7 Exact quote spans | `decide.find_conflicts` | Each event points at a real log line. |
| P10 Conflicts recorded | `decide.find_conflicts` | Two plausible causes is a finding. The composer must not pick one. |
| P22 Time-window retrieval | `decide.retrieve` | Logs are found by time, not by meaning. |
| P23 Code-built ordering | `decide.timeline` | Model output order is not event order. |
| P8 Dropped-finding check | `core/reflect.py` | Every event must appear in the write-up. |

## Next steps

1. Add retrieval over tool outputs (alerting, ticketing, deploy history) behind
   the same `select` method.
2. Let the model propose conflicts too. Code still checks they cite real findings.
