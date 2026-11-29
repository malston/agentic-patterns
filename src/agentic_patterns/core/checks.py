"""Code checks that run before any model judge. Cheap and repeatable."""

from agentic_patterns.core.contracts import Draft, Finding, Quote, Source


def bad_quotes(findings: list[Finding], sources: list[Source]) -> list[Quote]:
    """Quotes that are not an exact span of the source they name."""
    by_id = {s.id: s.text for s in sources}
    out = []
    for f in findings:
        for q in f.quotes:
            if q.source_id not in by_id or q.text not in by_id[q.source_id]:
                out.append(q)
    return out


def dropped_findings(findings: list[Finding], draft: Draft) -> list[str]:
    """Finding ids that no section carries. A finding the composer drops on a
    retry otherwise leaves no trace."""
    carried = {fid for s in draft.sections for fid in s.finding_ids}
    return [f.id for f in findings if f.id not in carried]


def unknown_finding_refs(findings: list[Finding], draft: Draft) -> list[str]:
    """Section references to findings that do not exist (invented support)."""
    known = {f.id for f in findings}
    return sorted({fid for s in draft.sections for fid in s.finding_ids} - known)


def uncovered_questions(question_ids: list[str], findings: list[Finding], gaps: list[str]) -> list[str]:
    """Questions with no finding and no stated gap. A gap names its question
    as an id prefix, as in "q3: no finding in the sources"."""
    answered = {f.question_id for f in findings if f.question_id}
    gapped = {g.split(":", 1)[0].strip() for g in gaps}
    return [q for q in question_ids if q not in answered and q not in gapped]
