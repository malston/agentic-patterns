from agentic_patterns.core.contracts import Quote
from agentic_patterns.core.model import FakeModel

from .contracts import Expense, Judgement

LUNCH = Expense(
    request_id="e1",
    amount=42.0,
    vendor="Corner Bistro",
    category="meals",
    memo="Lunch with a client to review the renewal",
    receipt_text="2 lunch specials 42.00",
)
OVER_LIMIT = LUNCH.model_copy(update={"request_id": "e2", "amount": 180.0})
BLOCKED = LUNCH.model_copy(update={"request_id": "e3", "vendor": "GiftCards4U"})


def fake_model(outcome="approve", section="3.1", quote="Lunch with a client") -> FakeModel:
    return FakeModel(
        {
            "judge": lambda p: Judgement(
                outcome=outcome,
                policy_section=section,
                reason="client meal under the limit",
                quotes=[Quote(source_id="memo", text=quote)],
            ),
        }
    )
