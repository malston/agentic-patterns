from agentic_patterns.cases.document_extraction import decide
from agentic_patterns.cases.document_extraction.contracts import Critique, Document, FieldReview
from agentic_patterns.cases.document_extraction.example import CRITIQUE, FIELDS, FORM, _f, fake_model
from agentic_patterns.cases.document_extraction.pipeline import build
from agentic_patterns.core.seams import model_imports


def outcomes(res):
    return {d.item_id: d.outcome for d in res.output.decisions.decisions}


def test_prioritise_mode_suggests_and_sends_the_ambiguous_field_to_review():
    res = build(fake_model()).run(FORM, "dx-1")
    assert outcomes(res) == {
        "policy_number": "accept_suggested",
        "loss_date": "accept_suggested",
        "loss_type": "accept_suggested",
        "estimate": "review",
    }
    assert res.output.review_order[0] == "estimate"


def test_hard_rule_beats_a_confident_critic():
    # "4,200" is an exact span, but breaks the numeric pattern. The critic says 5.
    crit = Critique(
        reviews=[r if r.name != "estimate" else FieldReview(name="estimate", score=5) for r in CRITIQUE.reviews]
    )
    res = build(fake_model(FIELDS, crit)).run(FORM, "dx-1")
    est = next(d for d in res.output.decisions.decisions if d.item_id == "estimate")
    assert est.outcome == "review"
    assert any("breaks rule" in r for r in est.reasons)
    assert not any("exact span" in r for r in est.reasons)


def test_empty_field_has_its_own_route():
    fields = [f if f.name != "loss_date" else _f("loss_date", None, None) for f in FIELDS]
    res = build(fake_model(fields)).run(FORM, "dx-1")
    assert outcomes(res)["loss_date"] == "review_empty"


def test_unknown_form_escalates():
    res = build(fake_model()).run(Document(request_id="x", text="A shopping list"), "x")
    assert res.escalation.reason == "UNKNOWN_FORM"


def test_decision_code_has_no_model_import():
    assert model_imports(decide) == []
