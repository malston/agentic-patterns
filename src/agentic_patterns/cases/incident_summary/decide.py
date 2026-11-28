"""Code stages for the incident summary. No model import here (seam test)."""

from itertools import combinations

from agentic_patterns.core.checks import bad_quotes
from agentic_patterns.core.contracts import Conflict, Source
from agentic_patterns.core.reflect import ComposeInput
from agentic_patterns.core.retrieval import TimeWindow
from agentic_patterns.core.stages import Escalate

from .contracts import Analysed, Bundle, IncidentRequest

SINGLE_VALUED = {"cause"}  # attributes where two different values cannot both be true


def retrieve(logs: list[Source]):
    def run(req: IncidentRequest) -> Bundle:
        hits = [s for s in TimeWindow(logs, req.start, req.end).select() if s.meta.get("service") == req.service]
        if not hits:
            raise Escalate("NO_EVENTS", f"no log lines for {req.service} in the window")
        return Bundle(request=req, sources=hits)

    return run


def find_conflicts(a: Analysed) -> Analysed:
    """Code finds disagreement. The composer must not pick a winner."""
    bad = bad_quotes(a.report.findings, a.sources)
    if bad:
        raise Escalate("QUOTE_NOT_FOUND", "an event quote is not an exact log span", bad)
    conflicts = list(a.report.conflicts)
    for f, g in combinations(a.report.findings, 2):
        if f.attribute == g.attribute and f.attribute in SINGLE_VALUED and f.value != g.value:
            conflicts.append(
                Conflict(finding_a=f.id, finding_b=g.id, kind="hard", note=f"two values for {f.attribute}")
            )
    return a.model_copy(update={"report": a.report.model_copy(update={"conflicts": conflicts})})


def timeline(a: Analysed) -> list[str]:
    """Order events by the timestamp of the log line they quote, not by model order."""
    ts = {s.id: s.timestamp for s in a.sources}
    rows = []
    for f in a.report.findings:
        when = min(ts[q.source_id] for q in f.quotes)
        rows.append((when, f.id, f.claim))
    return [f"{w.isoformat()} {fid} {claim}" for w, fid, claim in sorted(rows)]


def to_compose(a: Analysed) -> ComposeInput:
    ctx = {"timeline": "\n".join(timeline(a))}
    if a.report.conflicts:
        ctx["open_questions"] = "; ".join(f"{c.finding_a} vs {c.finding_b}: {c.note}" for c in a.report.conflicts)
    return ComposeInput(report=a.report, sources=a.sources, context=ctx)
