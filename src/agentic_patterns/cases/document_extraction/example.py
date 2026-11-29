from agentic_patterns.core.contracts import Quote
from agentic_patterns.core.model import FakeModel

from .contracts import Critique, Document, ExtractedField, Extraction, FieldReview

FORM = Document(
    request_id="dx-1",
    text="""First notice of loss
Policy number: POL-123456
Date of loss: 2026-11-02
Type of loss: water damage, kitchen
Repair estimate: 4,200 (contractor) or 3,900 (insurer)
""",
)


def _f(name, value, quote):
    return ExtractedField(name=name, value=value, quote=Quote(source_id="form", text=quote) if quote else None)


FIELDS = [
    _f("policy_number", "POL-123456", "Policy number: POL-123456"),
    _f("loss_date", "2026-11-02", "Date of loss: 2026-11-02"),
    _f("loss_type", "water damage", "Type of loss: water damage, kitchen"),
    _f("estimate", "4,200", "Repair estimate: 4,200 (contractor)"),
]

CRITIQUE = Critique(
    reviews=[
        FieldReview(name="policy_number", score=5),
        FieldReview(name="loss_date", score=5),
        FieldReview(name="loss_type", score=4),
        FieldReview(name="estimate", score=2, issues=["ambiguity: two estimates on the form"]),
    ]
)


def fake_model(fields=FIELDS, critique=CRITIQUE) -> FakeModel:
    return FakeModel({"extract": lambda p: Extraction(fields=fields), "critic": lambda p: critique})
