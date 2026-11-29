"""Run expense approval once. Uses the fake model; pass --real to call Claude
(needs the `anthropic` extra and credentials)."""

import sys

from .example import LUNCH, fake_model
from .pipeline import build

if "--real" in sys.argv:
    from agentic_patterns.core.anthropic_model import AnthropicModel

    model = AnthropicModel()
else:
    model = fake_model()
res = build(model).run(LUNCH, LUNCH.request_id)
print(res.status)
print((res.output or res.escalation).model_dump_json(indent=2))
