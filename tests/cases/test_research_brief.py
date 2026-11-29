from agentic_patterns.cases.research_brief import decide
from agentic_patterns.cases.research_brief.example import CORPUS, REQUEST, fake_model
from agentic_patterns.cases.research_brief.pipeline import build
from agentic_patterns.core.seams import model_imports


def test_happy_path_states_the_unanswered_question_as_a_gap():
    res = build(CORPUS, fake_model()).run(REQUEST, "rb-1")
    assert res.status == "completed"
    assert res.output.citations == ["filing-1", "filing-2"]
    assert any(g.startswith("q3") for g in res.output.gaps)


def test_dropped_finding_escalates_after_three_drafts():
    model = fake_model(drop_on_every_draft=True)
    res = build(CORPUS, model).run(REQUEST, "rb-1")
    assert res.status == "escalated"
    assert res.escalation.reason == "GROUNDING_FAILED"
    assert [c[0] for c in model.calls].count("compose") == 3


def test_decision_code_has_no_model_import():
    assert model_imports(decide) == []
