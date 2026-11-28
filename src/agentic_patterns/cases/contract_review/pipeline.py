"""Contract review: split clauses, tag them, decide per clause in code against
the playbook, draft redlines for flagged clauses only."""

from pathlib import Path

from agentic_patterns.core.contracts import AnalysisReport
from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.policy import load_policy
from agentic_patterns.core.stages import CodeStage, ModelStage

from . import decide
from .contracts import Clauses, ContractRequest, Playbook, Redlines, Reviewed, Tagged

POLICY = Path(__file__).with_name("policy.toml")


def tag_prompt(c: Clauses) -> str:
    body = "\n".join(f"[{s.id}] {s.text}" for s in c.clauses)
    return (
        "For each clause, give attribute = clause type and value = the term in plain words. "
        f"Quote the exact words. Do not judge the clause.\n{body}"
    )


def redline_prompt(r: Reviewed) -> str:
    items = "\n".join(f"{d.item_id}: {d.reasons[0]} | {d.evidence[0].text}" for d in decide.needs_redline(r))
    return f"Draft replacement wording for each flagged clause only.\n{items}"


def build(model: ModelClient, policy_path: Path = POLICY) -> Pipeline:
    book = load_policy(policy_path, Playbook)
    return Pipeline(
        "contract_review",
        [
            CodeStage("split", ContractRequest, Clauses, decide.split),
            ModelStage(
                "tag",
                Clauses,
                Tagged,
                model,
                tag_prompt,
                schema=AnalysisReport,
                merge=lambda c, r: Tagged(clauses=c, report=r),
            ),
            CodeStage("review", Tagged, Reviewed, decide.review(book)),
            ModelStage(
                "redline", Reviewed, Reviewed, model, redline_prompt, schema=Redlines, merge=decide.attach_redlines
            ),
        ],
    )
