"""Sample data and a fake model so the skeleton runs offline."""

from agentic_patterns.core.contracts import AnalysisReport, Draft, Finding, Quote, Section, Source
from agentic_patterns.core.model import FakeModel

from .contracts import BriefRequest, Question

CORPUS = [
    Source(id="filing-1", text="Revenue grew 12% in the year, driven by the services segment."),
    Source(id="filing-2", text="The company has one lender. The credit line matures in 2028."),
    Source(id="news-1", text="A local paper reports the founder plans to step down."),
]

REQUEST = BriefRequest(
    request_id="rb-1",
    topic="target company",
    questions=[
        Question(id="q1", text="How fast is revenue growing?"),
        Question(id="q2", text="What debt does the company carry with its lender?"),
        Question(id="q3", text="Is there pending litigation?"),
    ],
)

FINDINGS = [
    Finding(
        id="f1",
        claim="Revenue grew 12%.",
        question_id="q1",
        quotes=[Quote(source_id="filing-1", text="Revenue grew 12% in the year")],
    ),
    Finding(
        id="f2",
        claim="One lender; the line matures in 2028.",
        question_id="q2",
        quotes=[Quote(source_id="filing-2", text="The credit line matures in 2028")],
    ),
]


def fake_model(drop_on_every_draft: bool = False) -> FakeModel:
    def compose(prompt: str) -> Draft:
        sections = [Section(heading="Growth", body="Revenue grew 12%.", finding_ids=["f1"])]
        if not drop_on_every_draft:
            sections.append(Section(heading="Debt", body="One lender, due 2028.", finding_ids=["f2"]))
        return Draft(request_id="rb-1", sections=sections, gaps=["q3: no finding in the sources"])

    return FakeModel(
        {
            "analyse": lambda p: AnalysisReport(request_id="rb-1", findings=FINDINGS),
            "compose": compose,
        }
    )
