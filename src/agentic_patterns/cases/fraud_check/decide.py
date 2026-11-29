"""Code scoring and routing for fraud checks. No model import here (seam test).

The model turns messy answers into features. Code turns features into a
score and a route. Agreement in a story is a signal, not proof: the input may
be forged, so the story can lower risk only a little, and never for a payment
whose base score is already at the block line.
"""

from dataclasses import dataclass

from agentic_patterns.core.checks import bad_quotes
from agentic_patterns.core.contracts import Decision, DecisionSet, Finding, Source
from agentic_patterns.core.stages import Escalate

from .contracts import Featured, FraudPolicy, Payment, Scored, StoryFeatures


def base_score(policy: FraudPolicy):
    """Runs on every payment. Cheap, fast, no model."""

    def run(p: Payment) -> Scored:
        w = policy.base_weights
        signals = {
            "new_payee": p.new_payee,
            "payee_under_7_days": p.payee_age_days < 7,
            "new_device": p.new_device,
            "amount_over_1000": p.amount > 1000,
        }
        reasons = [k for k, on in signals.items() if on]
        return Scored(payment=p, base=round(sum(w[k] for k in reasons), 4), reasons=reasons)

    return run


def held(policy: FraudPolicy):
    return lambda s: s.base >= policy.hold_threshold and s.payment.questionnaire is not None


def story_adjustment(policy: FraudPolicy, f: StoryFeatures) -> tuple[float, list[str]]:
    w = policy.story_weights
    adj, why = 0.0, []
    if f.story_consistent == "no":
        adj += w["story_inconsistent"]
        why.append("STORY_INCONSISTENT")
    if f.story_consistent == "unclear":
        adj += w["story_unclear"]
        why.append("STORY_UNCLEAR")
    if f.evidence_relevant == "no":
        adj += w["evidence_irrelevant"]
        why.append("EVIDENCE_IRRELEVANT")
    if f.evidence_relevant == "unclear":
        adj += w["evidence_unclear"]
        why.append("EVIDENCE_UNCLEAR")
    if f.missing_info:
        adj += w["per_missing_item"] * len(f.missing_info)
        why.append("MISSING_INFO")
    if f.story_consistent == "yes" and f.evidence_relevant == "yes":
        adj += w["story_consistent_and_relevant"]
    return max(adj, -policy.max_story_discount), why


def final_score(policy: FraudPolicy, x: Featured) -> tuple[float, list[str]]:
    s = x.scored
    if x.features is None:
        return s.base, s.reasons
    adj, why = story_adjustment(policy, x.features)
    score = s.base + adj
    if s.base >= policy.block_threshold:
        score = max(score, s.base)  # a consistent story cannot clear a high base score
    return round(score, 4), s.reasons + why


@dataclass(frozen=True)
class Assessment:
    """The outcome of the release rule: release, or escalate with a reason code."""

    reasons: list[str]
    escalation: str | None = None  # reason code, such as INVESTIGATE; None releases
    detail: str = ""

    @property
    def released(self) -> bool:
        return self.escalation is None


def assess(policy: FraudPolicy, x: Featured) -> Assessment:
    """The release-or-investigate rule, shared by route and replay so they agree."""
    p = x.scored.payment
    if x.features is not None and p.questionnaire:
        src = [Source(id="answers", text=p.questionnaire)]
        probe = [Finding(id="q", claim="q", quotes=[q]) for q in x.features.quotes]
        if bad_quotes(probe, src):
            return Assessment(x.scored.reasons, "QUOTE_NOT_FOUND", "a feature quotes words the customer did not write")
    score, reasons = final_score(policy, x)
    # A later independent signal moves a mid-risk case. It cannot move a high-risk one,
    # whether the base score or the story put it there.
    mid_risk = x.scored.base < policy.block_threshold and score < policy.block_threshold
    if score >= policy.release_below and p.issuer_approved and mid_risk:
        reasons = reasons + ["ISSUER_APPROVED"]
        score = policy.release_below - 0.01
    if score >= policy.release_below:
        return Assessment(reasons, "INVESTIGATE", f"score {score}: {', '.join(reasons)}")
    return Assessment(reasons)


def route(policy: FraudPolicy):
    def run(x: Featured) -> DecisionSet:
        p = x.scored.payment
        a = assess(policy, x)
        if not a.released:
            raise Escalate(a.escalation, a.detail)
        return DecisionSet(
            request_id=p.request_id, decisions=[Decision(item_id=p.request_id, outcome="release", reasons=a.reasons)]
        )

    return run
