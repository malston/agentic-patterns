"""Code stages for expense approval. No model import here (seam test).

Hard rules run first and the model cannot override them. The model answers
approve, reject or unsure, citing a policy section. Unsure is a valid answer:
it falls back to a person and records why.
"""

from agentic_patterns.core.checks import bad_quotes
from agentic_patterns.core.contracts import Decision, DecisionSet, Finding, Source
from agentic_patterns.core.stages import Escalate

from .contracts import Expense, ExpensePolicy, Judged, RuleChecked


def hard_rules(policy: ExpensePolicy):
    def run(e: Expense) -> RuleChecked:
        why = None
        if e.vendor.lower() in policy.vendor_blocklist:
            why = "vendor is on the blocklist"
        elif e.category in policy.limits and e.amount > policy.limits[e.category]:
            why = f"{e.category} limit is {policy.limits[e.category]}"
        elif e.amount > policy.receipt_required_over and not e.receipt_text:
            why = f"receipt required over {policy.receipt_required_over}"
        if why:
            return RuleChecked(
                expense=e, hard_reject=Decision(item_id=e.request_id, outcome="reject", reasons=[f"HARD_RULE: {why}"])
            )
        return RuleChecked(expense=e)

    return run


def needs_model(c: RuleChecked) -> bool:
    return c.hard_reject is None


def route(policy: ExpensePolicy):
    def run(j: Judged) -> DecisionSet:
        e = j.checked.expense
        if j.checked.hard_reject is not None:
            return DecisionSet(request_id=e.request_id, decisions=[j.checked.hard_reject])
        jd = j.judgement
        assert jd is not None
        sources = [Source(id="memo", text=e.memo), Source(id="receipt", text=e.receipt_text or "")]
        if bad_quotes([Finding(id="q", claim="q", quotes=[q]) for q in jd.quotes], sources):
            raise Escalate("QUOTE_NOT_FOUND", "the judgement quotes words not in the memo or receipt")
        if jd.outcome == "unsure":
            raise Escalate("AGENT_UNSURE", jd.reason)
        if jd.policy_section not in policy.sections:
            raise Escalate("UNKNOWN_SECTION", f"cited section {jd.policy_section!r} is not in the policy")
        reasons = [f"section {jd.policy_section}: {jd.reason}"]
        if jd.outcome == "reject":
            return DecisionSet(
                request_id=e.request_id,
                decisions=[Decision(item_id=e.request_id, outcome="reject", reasons=reasons, evidence=jd.quotes)],
            )
        if policy.autonomy == "suggest":
            outcome = "approve_suggested"
        elif e.amount > policy.review_over:
            raise Escalate("REVIEW_OVER_LIMIT", f"{e.amount} is over the review line {policy.review_over}")
        else:
            outcome = "approve"
        return DecisionSet(
            request_id=e.request_id,
            decisions=[Decision(item_id=e.request_id, outcome=outcome, reasons=reasons, evidence=jd.quotes)],
        )

    return run
