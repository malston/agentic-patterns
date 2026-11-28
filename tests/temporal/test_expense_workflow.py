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
