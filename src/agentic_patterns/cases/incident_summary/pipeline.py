"""Incident summary: time-window retrieval, events with log spans, a code-built
timeline, conflicts kept open, then a grounded write-up."""

from agentic_patterns.core.contracts import AnalysisReport, Source
from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.reflect import ComposeInput, ReflectStage
from agentic_patterns.core.stages import CodeStage, ModelStage

from . import decide
from .contracts import Analysed, Bundle, IncidentRequest


def extract_prompt(b: Bundle) -> str:
    lines = "\n".join(f"[{s.id}] {s.timestamp.isoformat()} {s.text}" for s in b.sources)
    return (
        "List each event as a finding. Quote the exact log text. Use attribute 'event' or 'cause'. "
        f"For a cause, put the cause in value.\n{lines}"
    )


def compose_prompt(c: ComposeInput, feedback: list[str]) -> str:
    fix = f" Fix: {feedback}" if feedback else ""
    return (
        "Write Impact, Timeline and Open questions sections. Do not resolve an open question. "
        f"Each section lists its finding ids.{fix}\n{c.context}\n{c.report.model_dump_json()}"
    )


def build(logs: list[Source], model: ModelClient) -> Pipeline:
    return Pipeline(
        "incident_summary",
        [
            CodeStage("retrieve", IncidentRequest, Bundle, decide.retrieve(logs)),
            ModelStage(
                "extract",
                Bundle,
                Analysed,
                model,
                extract_prompt,
                schema=AnalysisReport,
                merge=lambda b, r: Analysed(request=b.request, sources=b.sources, report=r),
            ),
            CodeStage("find_conflicts", Analysed, Analysed, decide.find_conflicts),
            CodeStage("to_compose", Analysed, ComposeInput, decide.to_compose),
            ReflectStage("compose", model, compose_prompt),
        ],
    )
