"""Expense approval end to end on a Temporal test server with time skipping.

These need Temporal's test server. The Python SDK downloads it on first use.
Run them with: uv run pytest -m temporal
"""

import asyncio
import json
import uuid
from datetime import timedelta

import pytest
from temporalio.testing import WorkflowEnvironment

from agentic_patterns.cases.expense_approval.example import BLOCKED, LUNCH, fake_model
from agentic_patterns.cases.expense_approval.temporal import case_input, pipelines
from agentic_patterns.core.temporal.messages import Review
from agentic_patterns.core.temporal.worker import build_worker
from agentic_patterns.core.temporal.workflow import CaseWorkflow

pytestmark = pytest.mark.temporal


async def _start(env, expense):
    wid = f"t-{uuid.uuid4()}"
    handle = await env.client.start_workflow(CaseWorkflow.run, case_input(expense), id=wid, task_queue="test")
    return handle


async def _wait_until_waiting(handle, what):
    for _ in range(100):
        if await handle.query(CaseWorkflow.waiting_for) == what:
            return
        await asyncio.sleep(0.05)
    raise AssertionError(f"workflow never waited for {what}")


def scenario(model, body):
    async def go():
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async with build_worker(env.client, pipelines(model), task_queue="test"):
                return await body(env)

    return asyncio.run(go())


def test_suggested_approval_waits_for_a_person_then_completes():
    async def body(env):
        h = await _start(env, LUNCH)
        await _wait_until_waiting(h, "confirmation")
        await h.signal(CaseWorkflow.review, Review(outcome="approve", reviewer="finance"))
        return await h.result()

    res = scenario(fake_model(), body)
    assert res.status == "reviewed"
    assert res.waited_for == "confirmation"
    assert res.review.outcome == "approve"
    assert json.loads(res.output_json)["decisions"][0]["outcome"] == "approve_suggested"


def test_hard_rule_reject_completes_without_a_person():
    async def body(env):
        h = await _start(env, BLOCKED)
        return await h.result()

    res = scenario(fake_model(), body)
    assert res.status == "completed"
    assert json.loads(res.output_json)["decisions"][0]["outcome"] == "reject"


def test_escalation_waits_and_records_the_reviewer():
    async def body(env):
        h = await _start(env, LUNCH)
        await _wait_until_waiting(h, "escalation")
        await h.signal(CaseWorkflow.review, Review(outcome="reject", reviewer="finance", note="no client named"))
        return await h.result()

    res = scenario(fake_model(outcome="unsure"), body)
    assert res.status == "reviewed"
    assert json.loads(res.escalation_json)["reason"] == "AGENT_UNSURE"
    assert res.review.reviewer == "finance"


def test_no_review_times_out_after_the_policy_window():
    async def body(env):
        h = await _start(env, LUNCH)
        await env.sleep(timedelta(hours=73))  # time skipping: no real wait
        return await h.result()

    res = scenario(fake_model(), body)
    assert res.status == "review_timed_out"
    assert res.waited_for == "confirmation"


def test_a_review_sent_before_the_workflow_waits_is_ignored():
    async def body(env):
        h = await _start(env, LUNCH)
        # Sent while the stages are still running: nobody has seen the escalation yet.
        await h.signal(CaseWorkflow.review, Review(outcome="approve", reviewer="early"))
        await _wait_until_waiting(h, "escalation")
        await env.sleep(timedelta(hours=73))
        return await h.result()

    res = scenario(fake_model(outcome="unsure"), body)
    assert res.status == "review_timed_out"
    assert res.review is None


def test_confirmation_on_an_output_with_no_decisions_fails_the_workflow():
    from temporalio.client import WorkflowFailureError

    from agentic_patterns.cases.research_brief import example as rb
    from agentic_patterns.cases.research_brief.pipeline import build as build_brief
    from agentic_patterns.core.temporal.messages import CaseInput

    async def go():
        async with await WorkflowEnvironment.start_time_skipping() as env:
            brief = {"research_brief": build_brief(rb.CORPUS, rb.fake_model())}
            async with build_worker(env.client, brief, task_queue="test"):
                inp = CaseInput(
                    case="research_brief",
                    request_id="rb-1",
                    request_json=rb.REQUEST.model_dump_json(),
                    confirm_outcomes=["approve_suggested"],
                )
                # The timeout makes a regression fail fast: without the fix the task retries forever.
                h = await env.client.start_workflow(
                    CaseWorkflow.run,
                    inp,
                    id=f"t-{uuid.uuid4()}",
                    task_queue="test",
                    execution_timeout=timedelta(minutes=1),
                )
                with pytest.raises(WorkflowFailureError) as e:
                    await h.result()
                return e.value.cause

    cause = asyncio.run(go())
    assert cause.type == "UnknownOutputShape"


def test_send_review_refuses_when_the_workflow_is_not_waiting():
    from agentic_patterns.core.temporal.client import send_review

    async def body(env):
        h = await _start(env, BLOCKED)
        await h.result()  # a hard-rule reject: completes without waiting
        return await send_review(h, Review(outcome="approve", reviewer="cli"))

    with pytest.raises(RuntimeError, match="not waiting for a review"):
        scenario(fake_model(), body)


def test_send_review_delivers_when_the_workflow_waits():
    from agentic_patterns.core.temporal.client import send_review

    async def body(env):
        h = await _start(env, LUNCH)
        await _wait_until_waiting(h, "confirmation")
        waited = await send_review(h, Review(outcome="approve", reviewer="cli"))
        return waited, await h.result()

    waited, res = scenario(fake_model(), body)
    assert waited == "confirmation"
    assert res.status == "reviewed"
