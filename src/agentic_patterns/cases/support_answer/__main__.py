from .example import ARTICLES, TICKET, fake_model
from .pipeline import build

res = build(ARTICLES, fake_model()).run(TICKET, TICKET.request_id)
print(res.status)
print((res.output or res.escalation).model_dump_json(indent=2))
