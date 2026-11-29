"""Run any case pipeline as a Temporal workflow (decision D7).

Each stage runs as an activity. A stage that raises Escalate, or a result
that needs a person's confirmation, turns into a durable wait for a `review`
signal. The plain runner in core/pipeline.py stays for tests and demos.
"""
