from agentic_patterns.core.contracts import Quote
from agentic_patterns.core.model import FakeModel

from .contracts import Payment, StoryFeatures

LOW_RISK = Payment(request_id="p1", amount=40, new_payee=False, payee_age_days=400, new_device=False)
HELD = Payment(
    request_id="p2",
    amount=1500,
    new_payee=True,
    payee_age_days=30,
    new_device=False,
    questionnaire="I am paying my builder for the kitchen. The invoice number is 2231 and I met him at the house.",
)
HIGH_RISK = Payment(
    request_id="p3",
    amount=2500,
    new_payee=True,
    payee_age_days=2,
    new_device=True,
    questionnaire="It is for my nephew's school fees. The school asked me to pay this new account.",
)


def fake_model(consistent: str = "yes", relevant: str = "yes", quote: str = "The invoice number is 2231") -> FakeModel:
    return FakeModel(
        {
            "features": lambda p: StoryFeatures(
                story_consistent=consistent,
                evidence_relevant=relevant,
                quotes=[Quote(source_id="answers", text=quote)],
            ),
        }
    )
