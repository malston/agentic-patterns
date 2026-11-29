"""Code stages for document extraction. No model import here (seam test).

Confidence per field is computed in code from three signals: the quote is an
exact span, the critic score, and the field's hard rule. A broken hard rule
drops the field to the floor whatever the critic said. An empty field gets its
own route, because "no value on the form" and "missed by the extractor" look
the same to a score.
"""

import re

from agentic_patterns.core.contracts import Decision, DecisionSet
from agentic_patterns.core.stages import Escalate

from .contracts import Classified, Document, ExtractionPolicy, ExtractionResult, Reviewed


def classify(policy: ExtractionPolicy):
    def run(d: Document) -> Classified:
        text = d.text.lower()
        hits = [name for name, f in policy.forms.items() if any(k in text for k in f.keywords)]
        if len(hits) != 1:
            raise Escalate("UNKNOWN_FORM", f"form type matches: {hits or 'none'}")
        return Classified(doc=d, form_type=hits[0], required=policy.forms[hits[0]].required)

    return run


def score(policy: ExtractionPolicy):
    def run(r: Reviewed) -> ExtractionResult:
        text = r.extracted.classified.doc.text
        crit = {x.name: x for x in r.critique.reviews}
        got = {f.name: f for f in r.extracted.fields}
        decisions: list[Decision] = []
        conf: dict[str, float] = {}
        for name in r.extracted.classified.required:
            f = got.get(name)
            rule = policy.fields[name]
            if f is None or f.value is None:
                decisions.append(Decision(item_id=name, outcome="review_empty", reasons=["no value extracted"]))
                conf[name] = 0.0
                continue
            reasons = []
            c = crit.get(name)
            critic = (c.score if c else 1) / 5
            if c and c.issues:
                reasons += c.issues
            span_ok = f.quote is not None and f.quote.text in text and f.value in f.quote.text
            if not span_ok:
                reasons.append("quote is not an exact span holding the value")
            rule_ok = rule.pattern is None or re.fullmatch(rule.pattern, f.value) is not None
            if not rule_ok:
                reasons.append(f"value breaks rule {rule.pattern}")
            conf[name] = round(critic if (span_ok and rule_ok) else 0.2, 4)
            if conf[name] >= rule.cutoff:
                outcome = "accept" if policy.mode == "auto" else "accept_suggested"
            else:
                outcome = "review"
            ev = [f.quote] if f.quote else []
            decisions.append(
                Decision(item_id=name, outcome=outcome, reasons=reasons or [f"confidence {conf[name]}"], evidence=ev)
            )
        order = sorted(conf, key=lambda k: (conf[k], k))
        return ExtractionResult(
            form_type=r.extracted.classified.form_type,
            decisions=DecisionSet(request_id=r.extracted.classified.doc.request_id, decisions=decisions),
            review_order=order,
        )

    return run
