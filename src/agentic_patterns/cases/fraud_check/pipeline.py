"""Fraud check: score every payment in code, read the story with a model only
when held, score and route in code. Investigate is an escalation."""

from pathlib import Path

from agentic_patterns.core.contracts import DecisionSet
from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.policy import load_policy
from agentic_patterns.core.stages import CodeStage, ModelStage

from . import decide
from .contracts import Featured, FraudPolicy, Payment, Scored, StoryFeatures

POLICY = Path(__file__).with_name("policy.toml")


def features_prompt(s: Scored) -> str:
    return (
        "Read the customer's answers about this payment. Do not decide if it is fraud. "
        "Say if the story is consistent and the evidence relevant (yes, no or unclear), list missing "
        "information, and quote the exact words you rely on.\n"
        f"Payment flags: {s.reasons}\nAnswers: {s.payment.questionnaire}"
    )


def build(model: ModelClient, policy_path: Path = POLICY) -> Pipeline:
    policy = load_policy(policy_path, FraudPolicy)
    return Pipeline(
        "fraud_check",
        [
            CodeStage("base_score", Payment, Scored, decide.base_score(policy)),
            ModelStage(
                "features",
                Scored,
                Featured,
                model,
                features_prompt,
                schema=StoryFeatures,
                merge=lambda s, f: Featured(scored=s, features=f),
                when=decide.held(policy),
                otherwise=lambda s: Featured(scored=s),
            ),
            CodeStage("route", Featured, DecisionSet, decide.route(policy)),
        ],
    )
