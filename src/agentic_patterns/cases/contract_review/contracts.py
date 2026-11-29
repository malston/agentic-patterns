from pydantic import BaseModel

from agentic_patterns.core.contracts import AnalysisReport, DecisionSet, Source


class Rule(BaseModel):
    accept: list[str]
    redline: list[str] = []


class Playbook(BaseModel):
    required: list[str]
    rules: dict[str, Rule]


class ContractRequest(BaseModel):
    request_id: str
    text: str


class Clauses(BaseModel):
    request_id: str
    clauses: list[Source]
    preamble: list[str] = []  # lines before the first numbered clause, such as a title


class Tagged(BaseModel):
    clauses: Clauses
    report: AnalysisReport


class Redline(BaseModel):
    item_id: str
    text: str


class Redlines(BaseModel):
    redlines: list[Redline]


class Reviewed(BaseModel):
    """Per-clause decisions plus the scope note: what the review did not cover."""

    decisions: DecisionSet
    scope_note: list[str] = []
