from typing import Literal

from pydantic import BaseModel

from agentic_patterns.core.contracts import Quote

Tri = Literal["yes", "no", "unclear"]


class FraudPolicy(BaseModel):
    hold_threshold: float
    block_threshold: float
    release_below: float
    max_story_discount: float
    base_weights: dict[str, float]
    story_weights: dict[str, float]


class Payment(BaseModel):
    request_id: str
    amount: float
    new_payee: bool
    payee_age_days: int
    new_device: bool
    questionnaire: str | None = None  # the customer's answers, if the payment was held
    issuer_approved: bool | None = None  # a later, independent signal


class Scored(BaseModel):
    payment: Payment
    base: float
    reasons: list[str]


class StoryFeatures(BaseModel):
    """What the model reads out of the customer's answers. Categories, not a
    probability: a model is weak at calibrated numbers, and it never decides."""

    story_consistent: Tri
    evidence_relevant: Tri
    missing_info: list[str] = []
    quotes: list[Quote] = []


class Featured(BaseModel):
    scored: Scored
    features: StoryFeatures | None = None  # None: the cheap path released it
