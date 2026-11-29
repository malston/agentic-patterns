"""Workflow inputs and outputs. Dataclasses with plain fields, so Temporal's
default JSON converter handles them. Stage payloads travel as JSON strings."""

from dataclasses import dataclass, field


@dataclass
class CaseInput:
    case: str
    request_id: str
    request_json: str
    review_timeout_seconds: int = 72 * 3600
    confirm_outcomes: list[str] = field(default_factory=list)  # outcomes a person must confirm


@dataclass
class StageCall:
    case: str
    stage: str
    request_id: str
    payload_json: str


@dataclass
class StageReturn:
    payload_json: str | None = None  # the stage output, when it completed
    escalation_json: str | None = None  # an Escalation, when the stage escalated


@dataclass
class Review:
    """A person's decision, sent to a waiting workflow as the `review` signal."""

    outcome: str
    reviewer: str
    note: str = ""


@dataclass
class CaseResult:
    # completed: no person needed. reviewed: a person decided after an escalation
    # or a confirmation. review_timed_out: nobody decided before the timeout.
    status: str
    output_json: str | None = None
    escalation_json: str | None = None
    review: Review | None = None
    waited_for: str | None = None  # "escalation" or "confirmation"
