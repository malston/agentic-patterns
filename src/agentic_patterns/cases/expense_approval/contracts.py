from typing import Literal

from pydantic import BaseModel

from agentic_patterns.core.contracts import Decision, Quote


class ExpensePolicy(BaseModel):
    autonomy: Literal["suggest", "auto"]
    review_over: float
    review_timeout_hours: int = 72
    receipt_required_over: float
    vendor_blocklist: list[str]
    sections: dict[str, str]
    limits: dict[str, float]


class Expense(BaseModel):
    request_id: str
    amount: float
    vendor: str
    category: str
    memo: str
    receipt_text: str | None = None


class RuleChecked(BaseModel):
    expense: Expense
    hard_reject: Decision | None = None  # set when a hard rule fired


class Judgement(BaseModel):
    """What the model returns. A category, not a confidence number."""

    outcome: Literal["approve", "reject", "unsure"]
    policy_section: str | None = None
    reason: str = ""
    quotes: list[Quote] = []


class Judged(BaseModel):
    checked: RuleChecked
    judgement: Judgement | None = None
