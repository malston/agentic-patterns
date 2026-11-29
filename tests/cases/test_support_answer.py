from agentic_patterns.cases.support_answer import decide
from agentic_patterns.cases.support_answer.example import ARTICLES, CHARGEBACK, TICKET, VAGUE, fake_model
from agentic_patterns.cases.support_answer.pipeline import build
from agentic_patterns.core.seams import model_imports


def test_clear_question_takes_the_cheap_path_and_answers():
    model = fake_model()
    res = build(ARTICLES, model).run(TICKET, TICKET.request_id)
    assert res.status == "completed"
    assert res.output.context["route_path"] == "cheap"
    assert "route" not in [c[0] for c in model.calls]


def test_vague_question_falls_back_to_the_model_router():
    model = fake_model()
    res = build(ARTICLES, model).run(VAGUE, VAGUE.request_id)
    assert res.output.context["route_path"] == "costly"
    assert [c[0] for c in model.calls][0] == "route"


def test_guideline_escalation_names_the_guideline():
    res = build(ARTICLES, fake_model()).run(CHARGEBACK, CHARGEBACK.request_id)
    assert res.status == "escalated"
    assert res.escalation.reason == "GUIDELINE_G1"


def test_never_offer_a_human_twice_in_a_row():
    first = TICKET.model_copy(update={"message": "I am angry. Where are the Settings?", "turn": 2})
    assert build(ARTICLES, fake_model()).run(first, "x").output.context["action"] == "offer_human"
    again = first.model_copy(update={"offered_human_last_turn": True})
    assert build(ARTICLES, fake_model()).run(again, "x").output.context["action"] == "answer"


def test_banned_promise_escalates_after_retries():
    res = build(ARTICLES, fake_model(reply="We guarantee a full refund.")).run(TICKET, TICKET.request_id)
    assert res.status == "escalated"
    assert res.escalation.reason == "GROUNDING_FAILED"


def test_decision_code_has_no_model_import():
    assert model_imports(decide) == []


def test_a_guideline_with_first_turn_ok_false_cannot_offer_a_human_on_turn_1():
    cancel = TICKET.model_copy(update={"message": "I want to cancel. Where are the Settings?"})
    assert build(ARTICLES, fake_model()).run(cancel, "x").output.context["action"] == "answer"
    later = cancel.model_copy(update={"turn": 2})
    assert build(ARTICLES, fake_model()).run(later, "x").output.context["action"] == "offer_human"
