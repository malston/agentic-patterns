"""Code stages for the support answer. No model import here (seam test)."""

from agentic_patterns.core.contracts import Section, Source
from agentic_patterns.core.reflect import ComposeInput
from agentic_patterns.core.retrieval import TopK
from agentic_patterns.core.stages import Escalate

from .contracts import Analysed, Bundle, RouteCall, Routed, SupportPolicy, Ticket


def cheap_route(policy: SupportPolicy, t: Ticket) -> tuple[RouteCall, float]:
    """Stand-in for a small trained classifier. Returns a route and a score."""
    text = t.message.lower()
    hits = [g for g in policy.guidelines if any(k in text for k in g.keywords)]
    if len(hits) == 1:
        g = hits[0]
        return RouteCall(action=g.action, guideline_id=g.id, reason="keyword"), 0.9
    return RouteCall(action="answer", reason="no single guideline matched"), 0.3


def behaviour_rules(policy: SupportPolicy, r: Routed) -> Routed:
    """Hard rules on top of any router, cheap or costly."""
    route = r.route
    g = next((g for g in policy.guidelines if g.id == route.guideline_id), None)
    if route.action == "offer_human" and r.ticket.offered_human_last_turn:
        route = route.model_copy(update={"action": "answer", "reason": "never offer a human twice in a row"})
    if route.action in ("escalate", "offer_human") and r.ticket.turn == 1 and not (g and g.first_turn_ok):
        reason = f"no first-turn {route.action} unless the guideline allows it"
        route = route.model_copy(update={"action": "answer", "reason": reason})
    if route.action == "escalate":
        raise Escalate(f"GUIDELINE_{route.guideline_id or 'NONE'}", route.reason)
    return r.model_copy(update={"route": route})


def retrieve(articles: list[Source], k: int):
    def run(r: Routed) -> Bundle:
        hits = TopK(articles, k=k).select(r.ticket.message)
        if not hits:
            raise Escalate("NO_ARTICLE", "no help article matches the question")
        return Bundle(routed=r, sources=hits)

    return run


def to_compose(a: Analysed) -> ComposeInput:
    route = a.routed.route
    return ComposeInput(
        report=a.report,
        sources=a.sources,
        context={"action": route.action, "guideline_id": route.guideline_id or "", "route_path": a.routed.path},
    )


def banned_phrase_judge(policy: SupportPolicy):
    """A code policy check. It runs inside the compose loop, like A4's policy gate."""

    def judge(draft, report) -> list[str]:
        bad: list[Section] = [s for s in draft.sections if any(p in s.body.lower() for p in policy.banned_phrases)]
        return [s.heading for s in bad]

    return judge
