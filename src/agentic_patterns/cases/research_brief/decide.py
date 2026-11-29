"""Code stages for the research brief. No model import here (seam test)."""

from agentic_patterns.core.checks import uncovered_questions
from agentic_patterns.core.contracts import Source
from agentic_patterns.core.reflect import ComposeInput
from agentic_patterns.core.retrieval import TopK
from agentic_patterns.core.stages import Escalate

from .contracts import Analysed, BriefRequest, Bundle


def retrieve(corpus: list[Source], k: int):
    def run(req: BriefRequest) -> Bundle:
        store = TopK(corpus, k=k)
        seen: dict[str, Source] = {}
        for q in req.questions:  # one search per question, not one per topic
            for s in store.select(f"{req.topic} {q.text}"):
                seen.setdefault(s.id, s)
        if not seen:
            raise Escalate("NO_SOURCES", "retrieval found nothing for any question")
        return Bundle(request=req, sources=list(seen.values()))

    return run


def coverage(a: Analysed) -> ComposeInput:
    """Turn a silent omission into a stated gap before anything is written."""
    missing = uncovered_questions([q.id for q in a.request.questions], a.report.findings, a.report.gaps)
    report = a.report.model_copy(update={"gaps": a.report.gaps + [f"{q}: no finding in the sources" for q in missing]})
    return ComposeInput(report=report, sources=a.sources)
