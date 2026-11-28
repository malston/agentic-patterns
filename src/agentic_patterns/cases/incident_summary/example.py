from datetime import datetime

from agentic_patterns.core.contracts import AnalysisReport, Draft, Finding, Quote, Section, Source
from agentic_patterns.core.model import FakeModel

from .contracts import IncidentRequest


def _log(i: str, hh: int, mm: int, text: str, service: str = "checkout") -> Source:
    return Source(id=i, kind="log", text=text, timestamp=datetime(2026, 11, 20, hh, mm), meta={"service": service})


LOGS = [
    _log("l1", 12, 0, "deploy v42 started"),
    _log("l2", 12, 4, "p99 latency 2400ms above SLO"),
    _log("l3", 12, 6, "cache hit ratio dropped to 3%"),
    _log("l4", 12, 9, "db connection pool exhausted"),
    _log("l5", 12, 30, "rollback to v41 complete"),
    _log("x1", 12, 5, "unrelated batch job finished", service="reports"),
]

REQUEST = IncidentRequest(
    request_id="inc-1", service="checkout", start=datetime(2026, 11, 20, 11, 55), end=datetime(2026, 11, 20, 13, 0)
)


def F(fid, sid, text, attr="event", value=None):
    return Finding(id=fid, claim=text, attribute=attr, value=value, quotes=[Quote(source_id=sid, text=text)])


# Model order is deliberately scrambled. Code orders the timeline.
FINDINGS = [
    F("f5", "l5", "rollback to v41 complete"),
    F("f1", "l1", "deploy v42 started"),
    F("f2", "l2", "p99 latency 2400ms"),
    F("f3", "l3", "cache hit ratio dropped to 3%", attr="cause", value="cold cache"),
    F("f4", "l4", "db connection pool exhausted", attr="cause", value="pool exhaustion"),
]


def fake_model() -> FakeModel:
    ids = [f.id for f in FINDINGS]
    return FakeModel(
        {
            "extract": lambda p: AnalysisReport(request_id="inc-1", findings=FINDINGS),
            "compose": lambda p: Draft(
                request_id="inc-1",
                sections=[
                    Section(
                        heading="Impact", body="Checkout latency breached SLO for about 25 minutes.", finding_ids=["f2"]
                    ),
                    Section(
                        heading="Timeline",
                        body="Deploy, latency, cache drop, pool exhaustion, rollback.",
                        finding_ids=ids,
                    ),
                    Section(
                        heading="Open questions",
                        body="Cold cache or pool exhaustion: the logs do not settle it.",
                        finding_ids=["f3", "f4"],
                    ),
                ],
            ),
        }
    )
