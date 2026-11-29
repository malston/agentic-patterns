from agentic_patterns.core.contracts import AnalysisReport, Finding, Quote
from agentic_patterns.core.model import FakeModel

from .contracts import ContractRequest, Redline, Redlines

CONTRACT = ContractRequest(
    request_id="cr-1",
    text="""Master services agreement
1. Liability. The supplier's liability is unlimited for all claims.
2. Termination. Either party may end this agreement on 30 days notice.
3. Governing law. This agreement is governed by the laws of Ontario.
4. Notices. Notices go to the addresses on the order form.
""",
)


def F(fid, cid, quote, attr, value):
    return Finding(
        id=fid, claim=f"{attr} is {value}", attribute=attr, value=value, quotes=[Quote(source_id=cid, text=quote)]
    )


TAGS = [
    F("t1", "c1", "liability is unlimited", "liability_cap", "unlimited"),
    F("t2", "c2", "on 30 days notice", "termination", "30 days notice"),
    F("t3", "c3", "governed by the laws of Ontario", "governing_law", "ontario"),
]


def fake_model(redline_ids=("c1",)) -> FakeModel:
    return FakeModel(
        {
            "tag": lambda p: AnalysisReport(request_id="cr-1", findings=TAGS),
            "redline": lambda p: Redlines(
                redlines=[Redline(item_id=i, text="Liability is capped at 12 months fees.") for i in redline_ids]
            ),
        }
    )
