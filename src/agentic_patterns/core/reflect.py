"""Compose and validate, with a capped retry loop that ends in an escalation.

Use it for write-up jobs only. For decision jobs, escalate on the first failed
check: a composer can pass a retry by dropping the claim that failed.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel

from agentic_patterns.core.checks import bad_quotes, dropped_findings, unknown_finding_refs
from agentic_patterns.core.contracts import AnalysisReport, Draft, Source, ValidatedBrief
from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.stages import Escalate, Stage

MAX_COMPOSE_ATTEMPTS = 3

Composer = Callable[[AnalysisReport, list[str]], Draft]
Judge = Callable[[Draft, AnalysisReport], list[str]]  # returns unsupported section headings


def compose_and_validate(
    report: AnalysisReport,
    sources: list[Source],
    compose: Composer,
    judge: Judge | None = None,
    max_attempts: int = MAX_COMPOSE_ATTEMPTS,
) -> ValidatedBrief:
    bad = bad_quotes(report.findings, sources)
    if bad:
        raise Escalate("QUOTE_NOT_FOUND", f"{len(bad)} quote(s) not in their source", bad)
    feedback: list[str] = []
    problems: list[str] = []
    for _ in range(max_attempts):
        draft = compose(report, feedback)
        problems = []
        missing = dropped_findings(report.findings, draft)
        if missing:
            problems.append(f"DROPPED_FINDING {missing}")
        invented = unknown_finding_refs(report.findings, draft)
        if invented:
            problems.append(f"UNKNOWN_FINDING {invented}")
        for s in draft.sections:
            if not s.finding_ids:
                problems.append(f"UNCITED_SECTION {s.heading}")
        if not problems and judge is not None:
            problems = [f"UNSUPPORTED {h}" for h in judge(draft, report)]
        if not problems:
            cited = sorted({q.source_id for f in report.findings for q in f.quotes})
            # The analysis's gaps are kept whatever the composer wrote, so an
            # unanswered question cannot drop out of the brief.
            gaps = report.gaps + [g for g in draft.gaps if g not in report.gaps]
            return ValidatedBrief(
                request_id=report.request_id,
                sections=draft.sections,
                gaps=gaps,
                citations=cited,
            )
        feedback = problems
    raise Escalate(
        "GROUNDING_FAILED",
        f"still failing after {max_attempts} attempts: {problems}",
        [q for f in report.findings for q in f.quotes][:5],
    )


class ComposeInput(BaseModel):
    """What a compose stage reads: the analysis and the sources behind it."""

    report: AnalysisReport
    sources: list[Source]
    style: str = "plain"
    context: dict[str, str] = {}  # case data carried to the brief, such as a route


@dataclass
class ReflectStage(Stage):
    """A model composer inside the capped compose/validate loop.

    `judge` is optional. Code checks run first. A judge only sees drafts that
    already passed them.
    """

    name: str
    model: ModelClient
    prompt: Callable[[ComposeInput, list[str]], str]
    judge: Judge | None = None
    max_attempts: int = MAX_COMPOSE_ATTEMPTS
    input_type: type[BaseModel] = ComposeInput
    output_type: type[BaseModel] = ValidatedBrief
    kind: Literal["code", "model"] = "model"

    def run(self, value: BaseModel) -> BaseModel:
        assert isinstance(value, ComposeInput)

        def compose(report: AnalysisReport, feedback: list[str]) -> Draft:
            return self.model.structured(self.name, self.prompt(value, feedback), Draft)

        brief = compose_and_validate(value.report, value.sources, compose, self.judge, self.max_attempts)
        return brief.model_copy(update={"context": value.context})
