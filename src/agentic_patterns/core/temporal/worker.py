"""Build a worker for a set of case pipelines.

Run a local dev server first (`temporal server start-dev`), then for example:
    uv run python -m agentic_patterns.cases.expense_approval.temporal worker
"""

from collections.abc import Mapping

from temporalio.client import Client
from temporalio.worker import Worker

from agentic_patterns.core.pipeline import Pipeline

from .activities import StageActivities
from .workflow import CaseWorkflow

TASK_QUEUE = "agentic-patterns"


def build_worker(client: Client, pipelines: Mapping[str, Pipeline], task_queue: str = TASK_QUEUE) -> Worker:
    acts = StageActivities(pipelines)
    return Worker(
        client,
        task_queue=task_queue,
        workflows=[CaseWorkflow],
        activities=[acts.stage_names, acts.run_stage],
    )
