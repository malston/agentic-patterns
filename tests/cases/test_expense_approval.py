import tomllib

from agentic_patterns.cases.expense_approval import decide
from agentic_patterns.cases.expense_approval.example import BLOCKED, LUNCH, OVER_LIMIT, fake_model
from agentic_patterns.cases.expense_approval.pipeline import POLICY, build
from agentic_patterns.core.seams import model_imports


def auto_policy(tmp_path):
    text = POLICY.read_text().replace('autonomy = "suggest"', 'autonomy = "auto"')
    p = tmp_path / "policy.toml"
    p.write_text(text)
    assert tomllib.loads(text)["autonomy"] == "auto"
    return p


def test_suggest_mode_never_auto_approves():
    res = build(fake_model()).run(LUNCH, "e1")
    assert res.output.decisions[0].outcome == "approve_suggested"


def test_auto_mode_approves_under_the_line_and_escalates_over_it(tmp_path):
    p = auto_policy(tmp_path)
    assert (
        build(fake_model(), p).run(LUNCH.model_copy(update={"amount": 30.0}), "e1").output.decisions[0].outcome
        == "approve"
    )
    over_line = LUNCH.model_copy(update={"amount": 60.0})  # under the meals limit, over the review line
    assert build(fake_model(), p).run(over_line, "e1").escalation.reason == "REVIEW_OVER_LIMIT"


def test_hard_rules_reject_without_asking_the_model():
    for e in (OVER_LIMIT, BLOCKED):
        model = fake_model()
        res = build(model).run(e, e.request_id)
        assert res.output.decisions[0].outcome == "reject"
        assert res.output.decisions[0].reasons[0].startswith("HARD_RULE")
        assert model.calls == []


def test_unsure_is_a_valid_answer_that_goes_to_a_person():
    res = build(fake_model(outcome="unsure")).run(LUNCH, "e1")
    assert res.escalation.reason == "AGENT_UNSURE"


def test_invented_section_escalates():
    res = build(fake_model(section="9.9")).run(LUNCH, "e1")
    assert res.escalation.reason == "UNKNOWN_SECTION"


def test_decision_code_has_no_model_import():
    assert model_imports(decide) == []
