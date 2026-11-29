"""Research brief: retrieve per question, analyse, check coverage, compose."""

from agentic_patterns.core.contracts import AnalysisReport, Source, ValidatedBrief
from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.reflect import ComposeInput, ReflectStage
from agentic_patterns.core.stages import CodeStage, ModelStage

from . import decide
from .contracts import Analysed, BriefRequest, Bundle


def analyse_prompt(b: Bundle) -> str:
    qs = "\n".join(f"{q.id}: {q.text}" for q in b.request.questions)
    docs = "\n".join(f"[{s.id}] {s.text}" for s in b.sources)
    return (
        "For each question, write findings. Each finding quotes the exact words it rests on, "
        "names the question id, and cites the source id. Say what you could not find as a gap. "
        "List findings that disagree as conflicts.\n"
        f"Questions:\n{qs}\nSources:\n{docs}"
    )


def compose_prompt(c: ComposeInput, feedback: list[str]) -> str:
    fix = f"\nFix these problems from the last draft: {feedback}" if feedback else ""
    head = "Write one section per question. Every section lists the finding ids it carries."
    return f"{head}{fix}\n{c.report.model_dump_json()}"


def build(corpus: list[Source], model: ModelClient, k: int = 4) -> Pipeline:
    return Pipeline(
        "research_brief",
        [
            CodeStage("retrieve", BriefRequest, Bundle, decide.retrieve(corpus, k)),
            ModelStage(
                "analyse",
                Bundle,
                Analysed,
                model,
                analyse_prompt,
                schema=AnalysisReport,
                merge=lambda b, r: Analysed(request=b.request, sources=b.sources, report=r),
            ),
            CodeStage("coverage", Analysed, ComposeInput, decide.coverage),
            ReflectStage("compose", model, compose_prompt),
        ],
    )


__all__ = ["build", "ValidatedBrief"]
