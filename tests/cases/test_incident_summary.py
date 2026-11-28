from agentic_patterns.cases.incident_summary import decide
from agentic_patterns.cases.incident_summary.example import LOGS, REQUEST, fake_model
from agentic_patterns.cases.incident_summary.pipeline import build
from agentic_patterns.core.contracts import AnalysisReport, Finding, Quote
from agentic_patterns.core.model import FakeModel
from agentic_patterns.core.seams import model_imports


def test_timeline_is_ordered_by_log_time_and_conflict_stays_open():
    res = build(LOGS, fake_model()).run(REQUEST, "inc-1")
    assert res.status == "completed"
    lines = res.output.context["timeline"].splitlines()
    assert [ln.split()[1] for ln in lines] == ["f1", "f2", "f3", "f4", "f5"]
    assert "f3 vs f4" in res.output.context["open_questions"]


def test_window_and_service_filter_drop_other_lines():
    model = fake_model()
    build(LOGS, model).run(REQUEST, "inc-1")
    assert "x1" not in model.calls[0][1]


def test_paraphrased_log_quote_escalates():
    bad = Finding(id="f1", claim="x", quotes=[Quote(source_id="l2", text="latency was very high")])
    model = FakeModel({"extract": lambda p: AnalysisReport(request_id="inc-1", findings=[bad])})
    res = build(LOGS, model).run(REQUEST, "inc-1")
    assert res.escalation.reason == "QUOTE_NOT_FOUND"


def test_decision_code_has_no_model_import():
    assert model_imports(decide) == []
