from typing import Literal

from pydantic import BaseModel

from agentic_patterns.core.contracts import AnalysisReport, Source

Action = Literal["escalate", "offer_human", "answer"]


class Guideline(BaseModel):
    id: str
    action: Action
    keywords: list[str]
    first_turn_ok: bool = True


class SupportPolicy(BaseModel):
    cheap_cutoff: float
    banned_phrases: list[str]
    guidelines: list[Guideline]


class Ticket(BaseModel):
    request_id: str
    message: str
    turn: int = 1
    offered_human_last_turn: bool = False


class RouteCall(BaseModel):
    """What the router returns: an action, a reason and the guideline that fired."""

    action: Action
    guideline_id: str | None = None
    reason: str = ""


class Routed(BaseModel):
    ticket: Ticket
    route: RouteCall
    path: Literal["cheap", "costly"]


class Bundle(BaseModel):
    routed: Routed
    sources: list[Source]


class Analysed(BaseModel):
    routed: Routed
    sources: list[Source]
    report: AnalysisReport
