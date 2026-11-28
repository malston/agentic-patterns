from typing import Literal

from pydantic import BaseModel, Field

from agentic_patterns.core.contracts import DecisionSet, Quote, Source


class FormRule(BaseModel):
    keywords: list[str]
    required: list[str]


class FieldRule(BaseModel):
    cutoff: float
    pattern: str | None = None


class ExtractionPolicy(BaseModel):
    mode: Literal["prioritise", "auto"]
    forms: dict[str, FormRule]
    fields: dict[str, FieldRule]


class Document(BaseModel):
    request_id: str
    text: str


class Classified(BaseModel):
    doc: Document
    form_type: str
    required: list[str]


class ExtractedField(BaseModel):
    name: str
    value: str | None = None  # None: the model found no value
    quote: Quote | None = None


class Extraction(BaseModel):
    fields: list[ExtractedField]


class Extracted(BaseModel):
    classified: Classified
    fields: list[ExtractedField]


class FieldReview(BaseModel):
    name: str
    score: int = Field(ge=1, le=5)  # critic pass, 1 = wrong, 5 = clearly right
    issues: list[str] = []  # extraction error, ambiguity, schema problem


class Critique(BaseModel):
    reviews: list[FieldReview]


class Reviewed(BaseModel):
    extracted: Extracted
    critique: Critique


class ExtractionResult(BaseModel):
    form_type: str
    decisions: DecisionSet
    review_order: list[str]  # lowest confidence first


__all__ = ["Source"]
