from .example import CORPUS, REQUEST, fake_model
from .pipeline import build

res = build(CORPUS, fake_model()).run(REQUEST, REQUEST.request_id)
print(res.status)
print((res.output or res.escalation).model_dump_json(indent=2))
