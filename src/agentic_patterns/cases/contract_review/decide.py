"""Code stages for contract review. No model import here (seam test).

Status words follow a verified / needs_review / issue_found split: a clause
with a right answer in the playbook is closed by code, a judgment call goes
to a person.
"""

import re

from agentic_patterns.core.checks import bad_quotes
from agentic_patterns.core.contracts import Decision, DecisionSet, Source
from agentic_patterns.core.stages import Escalate

from .contracts import Clauses, ContractRequest, Playbook, Redlines, Reviewed, Tagged

CLAUSE = re.compile(r"^(\d+)\.\s+(.*)$")


def split(req: ContractRequest) -> Clauses:
    """Parsing, not search. Every clause is read, including its continuation
    lines and sub-clauses such as "1.1", which join the clause above them.
    Lines before the first numbered clause are kept as the preamble, and the
    scope note names them, since they are not reviewed."""
    out: list[Source] = []
    preamble: list[str] = []
    for raw in req.text.splitlines():
        line = raw.strip()
        m = CLAUSE.match(line)
        if m:
            out.append(Source(id=f"c{m.group(1)}", kind="clause", text=m.group(2)))
        elif line and out:
            out[-1] = out[-1].model_copy(update={"text": f"{out[-1].text} {line}"})
        elif line:
            preamble.append(line)
    if not out:
        raise Escalate("NO_CLAUSES", "could not split the contract into numbered clauses")
    return Clauses(request_id=req.request_id, clauses=out, preamble=preamble)


def review(book: Playbook):
    def run(t: Tagged) -> Reviewed:
        bad = bad_quotes(t.report.findings, t.clauses.clauses)
        if bad:
            raise Escalate("QUOTE_NOT_FOUND", "a tag quotes words not in its clause", bad)
        decisions: list[Decision] = []
        seen_types: set[str] = set()
        tagged_clauses: set[str] = set()
        for f in t.report.findings:
            ctype, value = f.attribute or "", (f.value or "").lower()
            seen_types.add(ctype)
            tagged_clauses.update(q.source_id for q in f.quotes)
            rule = book.rules.get(ctype)
            if rule is None:
                status, why = "needs_review", f"no playbook rule for {ctype or 'untyped clause'}"
            elif value in rule.accept:
                status, why = "verified", f"{ctype}: '{value}' is in the accept list"
            elif value in rule.redline:
                status, why = "issue_found", f"{ctype}: '{value}' is in the redline list"
            else:
                status, why = "needs_review", f"{ctype}: '{value}' is a judgment call"
            decisions.append(Decision(item_id=f.quotes[0].source_id, outcome=status, reasons=[why], evidence=f.quotes))
        scope = [f"text before the first clause was not reviewed: {line}" for line in t.clauses.preamble]
        scope += [f"clause {c.id} was not tagged" for c in t.clauses.clauses if c.id not in tagged_clauses]
        for missing in sorted(set(book.required) - seen_types):
            decisions.append(
                Decision(
                    item_id=f"missing:{missing}",
                    outcome="issue_found",
                    reasons=[f"required clause {missing} is missing"],
                )
            )
        return Reviewed(decisions=DecisionSet(request_id=t.clauses.request_id, decisions=decisions), scope_note=scope)

    return run


def needs_redline(r: Reviewed) -> list[Decision]:
    return [d for d in r.decisions.decisions if d.outcome == "issue_found" and not d.item_id.startswith("missing:")]


def attach_redlines(r: Reviewed, red: Redlines) -> Reviewed:
    """The model only drafts wording. It cannot change a status."""
    by_id = {x.item_id: x.text for x in red.redlines}
    allowed = {d.item_id for d in needs_redline(r)}
    if set(by_id) - allowed:
        raise Escalate("REDLINE_OUT_OF_SCOPE", f"redlines for clauses not flagged: {sorted(set(by_id) - allowed)}")
    ds = [
        d.model_copy(update={"reasons": d.reasons + [f"redline: {by_id[d.item_id]}"]}) if d.item_id in by_id else d
        for d in r.decisions.decisions
    ]
    return r.model_copy(update={"decisions": r.decisions.model_copy(update={"decisions": ds})})
