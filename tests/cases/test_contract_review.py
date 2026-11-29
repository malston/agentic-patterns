from agentic_patterns.cases.contract_review import decide
from agentic_patterns.cases.contract_review.example import CONTRACT, fake_model
from agentic_patterns.cases.contract_review.pipeline import build
from agentic_patterns.core.seams import model_imports


def outcomes(res):
    return {d.item_id: d.outcome for d in res.output.decisions.decisions}


def test_each_clause_gets_a_code_decision():
    res = build(fake_model()).run(CONTRACT, "cr-1")
    assert res.status == "completed"
    assert outcomes(res) == {"c1": "issue_found", "c2": "verified", "c3": "needs_review"}


def test_scope_note_lists_untagged_clauses():
    res = build(fake_model()).run(CONTRACT, "cr-1")
    assert res.output.scope_note == [
        "text before the first clause was not reviewed: Master services agreement",
        "clause c4 was not tagged",
    ]


def test_redline_attaches_only_to_flagged_clause():
    res = build(fake_model()).run(CONTRACT, "cr-1")
    c1 = next(d for d in res.output.decisions.decisions if d.item_id == "c1")
    assert any(r.startswith("redline:") for r in c1.reasons)


def test_model_cannot_redline_an_unflagged_clause():
    res = build(fake_model(redline_ids=("c1", "c2"))).run(CONTRACT, "cr-1")
    assert res.status == "escalated"
    assert res.escalation.reason == "REDLINE_OUT_OF_SCOPE"


def test_missing_required_clause_is_an_issue():
    short = CONTRACT.model_copy(update={"text": "1. Liability. The supplier's liability is unlimited for all claims."})
    from agentic_patterns.cases.contract_review.contracts import Redlines
    from agentic_patterns.cases.contract_review.example import TAGS
    from agentic_patterns.core.contracts import AnalysisReport
    from agentic_patterns.core.model import FakeModel

    model = FakeModel(
        {
            "tag": lambda p: AnalysisReport(request_id="cr-1", findings=TAGS[:1]),
            "redline": lambda p: Redlines(redlines=[]),
        }
    )
    res = build(model).run(short, "cr-1")
    o = outcomes(res)
    assert o["missing:termination"] == "issue_found"
    assert o["missing:governing_law"] == "issue_found"


def test_decision_code_has_no_model_import():
    assert model_imports(decide) == []


def test_split_keeps_continuation_lines_and_sub_clauses_with_their_clause():
    from agentic_patterns.cases.contract_review.contracts import ContractRequest

    text = """Agreement
1. Liability is capped at the fees paid,
except for gross negligence, where liability is unlimited.
1.1 This cap applies per year.
2. Term. One year."""
    clauses = decide.split(ContractRequest(request_id="x", text=text)).clauses
    assert [c.id for c in clauses] == ["c1", "c2"]
    assert "except for gross negligence, where liability is unlimited." in clauses[0].text
    assert "1.1 This cap applies per year." in clauses[0].text


def test_text_before_the_first_clause_is_kept_and_named_in_the_scope_note():
    from agentic_patterns.cases.contract_review.contracts import ContractRequest

    req = ContractRequest(request_id="x", text="Agreement\nGoverned by the law of Mars.\n1. Term. One year.")
    assert decide.split(req).preamble == ["Agreement", "Governed by the law of Mars."]
    res = build(fake_model()).run(CONTRACT, "cr-1")
    assert "text before the first clause was not reviewed: Master services agreement" in res.output.scope_note
