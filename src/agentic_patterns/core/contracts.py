"""Typed contracts shared by every case.

Each case adds its own contracts on top. These are the ones every pipeline
needs: sources, quotes, findings, conflicts, and the three end states.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Source(BaseModel):
    """One input item: a document, a log line, a clause, a form, a message."""

    id: str
    text: str
    kind: str = "doc"
    timestamp: datetime | None = None
    meta: dict[str, str] = {}


class Quote(BaseModel):
    """An exact span of a source. Code checks it by substring match."""

    source_id: str
    text: str = Field(min_length=1)


class Finding(BaseModel):
    """A claim bound to the words that support it.

    There is no model-reported confidence here on purpose. Confidence is
    computed in code from source count and agreement (see confidence.py).
    """

    id: str
    claim: str = Field(min_length=1)
    quotes: list[Quote] = Field(min_length=1)
    attribute: str | None = None  # for decision jobs: what the claim is about
    value: str | None = None  # for decision jobs: the normalised value
    question_id: str | None = None  # for coverage checks against a question list


class Conflict(BaseModel):
    """Two findings that do not agree. Soft: can both be true. Hard: cannot."""

    finding_a: str
    finding_b: str
    kind: Literal["soft", "hard"]
    note: str = ""


class AnalysisReport(BaseModel):
    """Findings, the gaps the analysis could not fill, and the conflicts."""

    request_id: str
    findings: list[Finding]
    gaps: list[str] = []
    conflicts: list[Conflict] = []


class Section(BaseModel):
    """A section of a write-up. It names the findings it carries."""

    heading: str = Field(min_length=1)
    body: str = Field(min_length=1)
    finding_ids: list[str] = []


class Draft(BaseModel):
    request_id: str
    sections: list[Section]
    gaps: list[str] = []


class ValidatedBrief(BaseModel):
    """End state 1 (write-up jobs): a brief that cleared every check."""

    request_id: str
    sections: list[Section]
    gaps: list[str] = []
    citations: list[str]
    context: dict[str, str] = {}


class Decision(BaseModel):
    """End state 2 (decision jobs): one decided item, with reasons and evidence."""

    item_id: str
    outcome: str
    reasons: list[str] = []
    evidence: list[Quote] = []


class DecisionSet(BaseModel):
    request_id: str
    decisions: list[Decision]


class Escalation(BaseModel):
    """End state 3 (every job): hand to a person, with a reason code.

    It is written out like any other result. It is not an exception.
    """

    request_id: str
    stage: str
    reason: str = Field(min_length=1)  # a stable code, such as QUOTE_NOT_FOUND
    detail: str = ""
    evidence: list[Quote] = []
