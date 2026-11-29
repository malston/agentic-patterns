"""Shared core for every case skeleton.

Built from agent-pipeline (typed contracts, code translators, tool grants,
fail-loudly guardrails) plus the changes that let it run decision jobs:
code-only stages, an escalation end state, a conflicts field, quote spans,
a dropped-finding check, code-computed confidence and more retrieval modes.
"""
