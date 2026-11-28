"""Temporal pieces that run without a server: the pure rules and the
activities, through Temporal's in-process ActivityEnvironment."""

import asyncio
import json

import pytest
from temporalio.exceptions import ApplicationError
from temporalio.testing import ActivityEnvironment

from agentic_patterns.cases.expense_approval.example import BLOCKED, LUNCH, fake_model
from agentic_patterns.cases.expense_approval.temporal import CASE, case_input, pipelines
from agentic_patterns.core.temporal.activities import StageActivities
from agentic_patterns.core.temporal.messages import StageCall
from agentic_patterns.core.temporal.rules import needs_confirmation


def run(fn, arg):
    return asyncio.run(ActivityEnvironment().run(fn, arg))


def test_needs_confirmation():
    out = json.dumps({"decisions": [{"outcome": "approve_suggested"}]})
    assert needs_confirmation(out, ["approve_suggested"])
    assert not needs_confirmation(out, [])
    assert not needs_confirmation(json.dumps({"decisions": [{"outcome": "reject"}]}), ["approve_suggested"])


def test_case_input_follows_the_policy():
    inp = case_input(LUNCH)
    assert inp.confirm_outcomes == ["approve_suggested"]
    assert inp.review_timeout_seconds == 72 * 3600


def test_activities_walk_the_stages_like_the_plain_runner():
    acts = StageActivities(pipelines(fake_model()))
    names = run(acts.stage_names, CASE)
    assert names == ["hard_rules", "judge", "route"]
    payload = LUNCH.model_dump_json()
    for name in names:
        ret = run(acts.run_stage, StageCall(CASE, name, "e1", payload))
        assert ret.escalation_json is None
        payload = ret.payload_json
    assert json.loads(payload)["decisions"][0]["outcome"] == "approve_suggested"


def test_escalate_is_returned_not_raised():
    acts = StageActivities(pipelines(fake_model(outcome="unsure")))
    payload = LUNCH.model_dump_json()
    for name in ["hard_rules", "judge", "route"]:
        ret = run(acts.run_stage, StageCall(CASE, name, "e1", payload))
        if ret.escalation_json:
            break
        payload = ret.payload_json
    assert json.loads(ret.escalation_json)["reason"] == "AGENT_UNSURE"


def test_hard_rule_reject_needs_no_model_call():
    model = fake_model()
    acts = StageActivities(pipelines(model))
    ret = run(acts.run_stage, StageCall(CASE, "hard_rules", "e3", BLOCKED.model_dump_json()))
    ret = run(acts.run_stage, StageCall(CASE, "judge", "e3", ret.payload_json))
    assert model.calls == []


def test_unknown_stage_is_not_retried():
    acts = StageActivities(pipelines(fake_model()))
    with pytest.raises(ApplicationError) as e:
        run(acts.run_stage, StageCall(CASE, "nope", "e1", "{}"))
    assert e.value.non_retryable
