"""Run expense approval on Temporal (decision D7).

In suggest mode every approval waits for a person to confirm it. Any
escalation (unsure, unknown section, over the review line) also waits. A
hard-rule reject completes without a person.

    temporal server start-dev                       # terminal 1
    uv run python -m agentic_patterns.cases.expense_approval.temporal worker   # terminal 2 (add --real for Claude)
    uv run python -m agentic_patterns.cases.expense_approval.temporal start    # terminal 3
    uv run python -m agentic_patterns.cases.expense_approval.temporal review e1 approve
"""

import asyncio
import sys
from pathlib import Path

from temporalio.client import Client

from agentic_patterns.core.model import ModelClient
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.policy import load_policy
from agentic_patterns.core.temporal.client import send_review
from agentic_patterns.core.temporal.messages import CaseInput, Review
from agentic_patterns.core.temporal.worker import TASK_QUEUE, build_worker
from agentic_patterns.core.temporal.workflow import CaseWorkflow

from .contracts import Expense, ExpensePolicy
from .pipeline import POLICY, build

CASE = "expense_approval"


def pipelines(model: ModelClient, policy_path: Path = POLICY) -> dict[str, Pipeline]:
    return {CASE: build(model, policy_path)}


def case_input(expense: Expense, policy_path: Path = POLICY) -> CaseInput:
    policy = load_policy(policy_path, ExpensePolicy)
    return CaseInput(
        case=CASE,
        request_id=expense.request_id,
        request_json=expense.model_dump_json(),
        review_timeout_seconds=policy.review_timeout_hours * 3600,
        confirm_outcomes=["approve_suggested"] if policy.autonomy == "suggest" else [],
    )


def worker_model(real: bool) -> ModelClient:
    """The fake model by default. With real=True, Claude through the Anthropic
    SDK, with SDK retries off so Temporal's retry policy is the only one, and a
    request timeout under the activity's start-to-close timeout."""
    if not real:
        from .example import fake_model

        return fake_model()
    from agentic_patterns.core.anthropic_model import AnthropicModel

    return AnthropicModel(max_retries=0, timeout=240.0)


def workflow_id(request_id: str) -> str:
    return f"{CASE}-{request_id}"


async def _main(argv: list[str]) -> None:
    from .example import LUNCH

    client = await Client.connect("localhost:7233")
    cmd = argv[0] if argv else "start"
    if cmd == "worker":
        await build_worker(client, pipelines(worker_model(real="--real" in argv))).run()
    elif cmd == "start":
        h = await client.start_workflow(
            CaseWorkflow.run, case_input(LUNCH), id=workflow_id(LUNCH.request_id), task_queue=TASK_QUEUE
        )
        print(f"started {h.id}; send a review to finish it")
    elif cmd == "review":
        request_id, outcome = argv[1], argv[2]
        h = client.get_workflow_handle(workflow_id(request_id))
        try:
            await send_review(h, Review(outcome=outcome, reviewer="cli"))
        except RuntimeError as e:
            sys.exit(str(e))
        print(await h.result())


if __name__ == "__main__":
    asyncio.run(_main(sys.argv[1:]))
