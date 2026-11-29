"""Client-side helpers for people who act on a CaseWorkflow."""

from temporalio.client import WorkflowHandle

from .messages import Review
from .workflow import CaseWorkflow


async def send_review(handle: WorkflowHandle, review: Review) -> str:
    """Send a review only when the workflow is waiting for one.

    The workflow ignores a review that arrives before its wait starts, so a
    reviewer cannot approve a result they have not seen. Checking first tells
    the sender instead of leaving the review unused. Returns what the workflow
    was waiting for: "escalation" or "confirmation".
    """
    waiting = await handle.query(CaseWorkflow.waiting_for)
    if waiting is None:
        raise RuntimeError(f"{handle.id} is not waiting for a review; check its status and try again")
    await handle.signal(CaseWorkflow.review, review)
    return waiting
