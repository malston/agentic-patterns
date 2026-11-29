from agentic_patterns.core.contracts import AnalysisReport, Draft, Finding, Quote, Section, Source
from agentic_patterns.core.model import FakeModel

from .contracts import RouteCall, Ticket

ARTICLES = [
    Source(
        id="kb-12", text="To reset your password, open Settings and choose Reset password. A link is sent by email."
    ),
    Source(id="kb-40", text="Invoices can be downloaded from Billing. Refunds follow the refund policy page."),
]

TICKET = Ticket(request_id="sa-1", message="How do I reset my password?")
VAGUE = Ticket(request_id="sa-2", message="Your product broke my account settings and I want it fixed today.")
CHARGEBACK = Ticket(request_id="sa-3", message="I am filing a chargeback today.")

FINDING = Finding(
    id="f1",
    claim="Reset from Settings.",
    quotes=[Quote(source_id="kb-12", text="open Settings and choose Reset password")],
)


def fake_model(reply: str = "Open Settings and choose Reset password.") -> FakeModel:
    return FakeModel(
        {
            "route": lambda p: RouteCall(action="answer", reason="general question"),
            "analyse": lambda p: AnalysisReport(request_id="sa", findings=[FINDING]),
            "compose": lambda p: Draft(
                request_id="sa", sections=[Section(heading="Reply", body=reply, finding_ids=["f1"])]
            ),
        }
    )
