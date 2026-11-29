"""Live check of the real call shape. Costs money, so it runs only when asked:

    AGENTIC_LIVE=1 uv run pytest -m live

Credentials come from the environment or an `ant auth login` profile.
"""

import os

import pytest

from agentic_patterns.cases.expense_approval.example import LUNCH
from agentic_patterns.cases.expense_approval.pipeline import build
from agentic_patterns.core.anthropic_model import AnthropicModel

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("AGENTIC_LIVE") != "1", reason="set AGENTIC_LIVE=1 to call the real API"),
]


def test_expense_approval_runs_end_to_end_on_claude():
    model = AnthropicModel()
    res = build(model).run(LUNCH, LUNCH.request_id)
    assert res.status in ("completed", "escalated")
    judge = [c for c in model.calls if c.stage == "judge"]
    assert len(judge) == 1
    assert judge[0].request_id and judge[0].stop_reason == "end_turn"
    assert judge[0].output_tokens > 0
