from datetime import datetime

import pytest
from pydantic import BaseModel

from agentic_patterns.core import confidence
from agentic_patterns.core.cascade import cascade, pick_cutoff
from agentic_patterns.core.checks import bad_quotes, dropped_findings, uncovered_questions
from agentic_patterns.core.contracts import AnalysisReport, Draft, Finding, Quote, Section, Source
from agentic_patterns.core.pipeline import ContractMismatch, Pipeline
from agentic_patterns.core.plan import Plan, PlanStep, PlanViolation, validate_plan
from agentic_patterns.core.reflect import compose_and_validate
from agentic_patterns.core.retrieval import ClosedSet, TimeWindow, TopK
from agentic_patterns.core.stages import CodeStage, Escalate

SRC = [Source(id="s1", text="The cache was cold after the deploy."), Source(id="s2", text="Latency rose at noon.")]


def finding(fid, sid, text, **kw):
    return Finding(id=fid, claim=text, quotes=[Quote(source_id=sid, text=text)], **kw)


class A(BaseModel):
    n: int


class B(BaseModel):
    n: int


def test_pipeline_rejects_mismatched_contracts_at_build():
    s1 = CodeStage("one", A, A, lambda a: a)
    s2 = CodeStage("two", B, B, lambda b: b)
    with pytest.raises(ContractMismatch):
        Pipeline("bad", [s1, s2])


def test_pipeline_escalate_is_an_end_state_not_a_crash():
    def boom(a):
        raise Escalate("NEEDS_PERSON", "too big")

    res = Pipeline("p", [CodeStage("one", A, A, boom)]).run(A(n=1), "r1")
    assert res.status == "escalated"
    assert res.escalation.reason == "NEEDS_PERSON"
    assert res.escalation.stage == "one"


def test_pipeline_wrong_output_type_is_a_bug():
    res_stage = CodeStage("one", A, A, lambda a: B(n=a.n))
    with pytest.raises(ContractMismatch):
        Pipeline("p", [res_stage]).run(A(n=1), "r1")


def test_bad_quotes_needs_exact_span():
    good = finding("f1", "s1", "cache was cold")
    bad = finding("f2", "s1", "cache was warm")
    assert bad_quotes([good, bad], SRC) == bad.quotes


def test_dropped_findings():
    fs = [finding("f1", "s1", "cache was cold"), finding("f2", "s2", "Latency rose")]
    draft = Draft(request_id="r", sections=[Section(heading="h", body="b", finding_ids=["f1"])])
    assert dropped_findings(fs, draft) == ["f2"]


def test_uncovered_questions_allows_stated_gap():
    fs = [finding("f1", "s1", "cache was cold", question_id="q1")]
    assert uncovered_questions(["q1", "q2", "q3"], fs, ["q3: no source"]) == ["q2"]


def test_reflection_escalates_after_cap():
    fs = [finding("f1", "s1", "cache was cold"), finding("f2", "s2", "Latency rose")]
    report = AnalysisReport(request_id="r", findings=fs)
    calls = []

    def compose(rep, feedback):
        calls.append(feedback)
        return Draft(request_id="r", sections=[Section(heading="h", body="b", finding_ids=["f1"])])

    with pytest.raises(Escalate) as e:
        compose_and_validate(report, SRC, compose)
    assert e.value.reason == "GROUNDING_FAILED"
    assert len(calls) == 3
    assert "DROPPED_FINDING" in calls[1][0]


def test_uncovered_questions_matches_a_gap_by_exact_question_id():
    # q12's gap must not cover q1, and a passing mention is not a stated gap.
    assert uncovered_questions(["q1", "q12"], [], ["q12: not in sources"]) == ["q1"]
    assert uncovered_questions(["q1"], [], ["see q1 notes"]) == ["q1"]


def test_brief_keeps_every_gap_the_analysis_found_even_when_the_draft_drops_it():
    fs = [finding("f1", "s1", "cache was cold")]
    report = AnalysisReport(request_id="r", findings=fs, gaps=["q3: no finding in the sources"])

    def compose(rep, feedback):
        return Draft(request_id="r", sections=[Section(heading="h", body="b", finding_ids=["f1"])], gaps=["q4: extra"])

    brief = compose_and_validate(report, SRC, compose)
    assert brief.gaps == ["q3: no finding in the sources", "q4: extra"]


def test_retrieval_modes():
    assert [s.id for s in TopK(SRC, k=1).select("cache deploy")] == ["s1"]
    assert len(ClosedSet(SRC).select()) == 2
    timed = [
        Source(id="a", text="x", timestamp=datetime(2026, 1, 1, 12)),
        Source(id="b", text="y", timestamp=datetime(2026, 1, 2)),
    ]
    assert [s.id for s in TimeWindow(timed, datetime(2026, 1, 1), datetime(2026, 1, 1, 23)).select()] == ["a"]


def test_time_window_compares_naive_and_aware_times():
    from datetime import UTC

    naive_logs = [Source(id="a", text="x", timestamp=datetime(2026, 1, 1, 12))]
    aware = TimeWindow(naive_logs, datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, 23, tzinfo=UTC))
    assert [s.id for s in aware.select()] == ["a"]


def test_seam_check_flags_an_import_of_the_anthropic_client(tmp_path, monkeypatch):
    import importlib

    from agentic_patterns.core.seams import model_imports

    (tmp_path / "leaky_decide.py").write_text("from agentic_patterns.core.anthropic_model import AnthropicModel\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    mod = importlib.import_module("leaky_decide")
    assert model_imports(mod) == ["agentic_patterns.core.anthropic_model"]


def test_confidence_is_scaled_by_support():
    assert confidence.agreement(1, 0, min_sources=2) == 0.5
    assert confidence.agreement(2, 0) == 1.0
    assert confidence.agreement(0, 0) == 0.0
    assert confidence.weakest({"a": 0.9, "b": 0.4}) == ("b", 0.4)


def test_cascade_and_cutoff():
    assert cascade("x", lambda i: ("cheap", 0.9), lambda i: "big", 0.8) == ("cheap", "cheap")
    assert cascade("x", lambda i: ("cheap", 0.5), lambda i: "big", 0.8) == ("big", "costly")
    data = [(0.2, False), (0.5, True), (0.6, False), (0.9, True), (0.95, True)]
    assert pick_cutoff(data, 0.9) == 0.9
    assert pick_cutoff([(0.5, False)], 0.9) is None


def test_plan_guardrail():
    ok = Plan(
        steps=[
            PlanStep(step_id=1, intent="search", tool="search"),
            PlanStep(step_id=2, intent="emit", tool="emit_contract"),
        ]
    )
    validate_plan(ok, {"search"}, 3)
    with pytest.raises(PlanViolation):
        validate_plan(ok, set(), 3)
