from .example import HELD, fake_model
from .pipeline import build

res = build(fake_model()).run(HELD, HELD.request_id)
print(res.status)
print((res.output or res.escalation).model_dump_json(indent=2))
