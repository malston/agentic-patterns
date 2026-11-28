"""Expense approval: hard rules in code, a model judgement inside them, and a
route that respects the customer's autonomy setting."""

from pathlib import Path

from agentic_patterns.core.contracts import DecisionSet
from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.policy import load_policy
from agentic_patterns.core.stages import CodeStage, ModelStage

from . import decide
from .contracts import Expense, ExpensePolicy, Judged, Judgement, RuleChecked

POLICY = Path(__file__).with_name("policy.toml")


def judge_prompt(policy: ExpensePolicy):
    rules = "\n".join(f"{k}: {v}" for k, v in policy.sections.items())

    def prompt(c: RuleChecked) -> str:
        e = c.expense
        return (
            "Decide approve, reject or unsure against the policy. Cite one section. Quote the memo or receipt "
            f"words you rely on. Say unsure if the policy does not settle it.\nPolicy:\n{rules}\n"
            f"Expense: {e.amount} {e.vendor} ({e.category})\nMemo: {e.memo}\nReceipt: {e.receipt_text}"
        )

    return prompt


def build(model: ModelClient, policy_path: Path = POLICY) -> Pipeline:
    policy = load_policy(policy_path, ExpensePolicy)
    return Pipeline(
        "expense_approval",
        [
            CodeStage("hard_rules", Expense, RuleChecked, decide.hard_rules(policy)),
            ModelStage(
                "judge",
                RuleChecked,
                Judged,
                model,
                judge_prompt(policy),
                schema=Judgement,
                merge=lambda c, j: Judged(checked=c, judgement=j),
                when=decide.needs_model,
                otherwise=lambda c: Judged(checked=c),
            ),
            CodeStage("route", Judged, DecisionSet, decide.route(policy)),
        ],
    )
