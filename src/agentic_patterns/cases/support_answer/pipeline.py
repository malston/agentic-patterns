"""Support answer: route (cheap model first, costly fallback), then a grounded reply."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from agentic_patterns.core.cascade import cascade
from agentic_patterns.core.contracts import AnalysisReport, Source
from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.policy import load_policy
from agentic_patterns.core.reflect import ComposeInput, ReflectStage
from agentic_patterns.core.stages import CodeStage, ModelStage, Stage

from . import decide
from .contracts import Analysed, Bundle, RouteCall, Routed, SupportPolicy, Ticket

POLICY = Path(__file__).with_name("policy.toml")


@dataclass
class RouteStage(Stage):
    """Cascade: the cheap router takes most traffic, the model takes the rest."""

    policy: SupportPolicy
    model: ModelClient
    name: str = "route"
    input_type: type[BaseModel] = Ticket
    output_type: type[BaseModel] = Routed
    kind: Literal["code", "model"] = "model"

    def run(self, t: BaseModel) -> BaseModel:
        assert isinstance(t, Ticket)
        rules = "\n".join(f"{g.id} ({g.action}): {', '.join(g.keywords)}" for g in self.policy.guidelines)

        def cheap(x: Ticket):
            return decide.cheap_route(self.policy, x)

        def costly(x: Ticket):
            return self.model.structured(
                "route",
                "Pick escalate, offer_human or answer. Name the guideline that fired.\n"
                f"Guidelines:\n{rules}\nMessage: {x.message}",
                RouteCall,
            )

        route, path = cascade(t, cheap, costly, self.policy.cheap_cutoff)
        return Routed(ticket=t, route=route, path=path)


def analyse_prompt(b: Bundle) -> str:
    docs = "\n".join(f"[{s.id}] {s.text}" for s in b.sources)
    head = "Answer only from the articles. Quote the exact words. Say what they do not cover as a gap."
    return f"{head}\nQuestion: {b.routed.ticket.message}\n{docs}"


def compose_prompt(c: ComposeInput, feedback: list[str]) -> str:
    offer = " End by offering a person." if c.context.get("action") == "offer_human" else ""
    fix = f" Fix: {feedback}" if feedback else ""
    return f"Write the reply. Each section lists its finding ids.{offer}{fix}\n{c.report.model_dump_json()}"


def build(articles: list[Source], model: ModelClient, policy_path: Path = POLICY) -> Pipeline:
    policy = load_policy(policy_path, SupportPolicy)
    return Pipeline(
        "support_answer",
        [
            RouteStage(policy, model),
            CodeStage("behaviour_rules", Routed, Routed, lambda r: decide.behaviour_rules(policy, r)),
            CodeStage("retrieve", Routed, Bundle, decide.retrieve(articles, k=3)),
            ModelStage(
                "analyse",
                Bundle,
                Analysed,
                model,
                analyse_prompt,
                schema=AnalysisReport,
                merge=lambda b, r: Analysed(routed=b.routed, sources=b.sources, report=r),
            ),
            CodeStage("to_compose", Analysed, ComposeInput, decide.to_compose),
            ReflectStage("compose", model, compose_prompt, judge=decide.banned_phrase_judge(policy)),
        ],
    )
