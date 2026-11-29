"""Pure helpers the workflow calls. Kept free of Temporal and I/O so they
are deterministic and testable offline."""

import json


def needs_confirmation(output_json: str, confirm_outcomes: list[str]) -> bool:
    """True when any decision in the output has an outcome a person must
    confirm, such as approve_suggested in suggest mode.

    The output is a DecisionSet, or a case result that holds one under
    `decisions` (contract_review, document_extraction). Any other shape raises
    ValueError when confirmation is configured, rather than passing silently.
    """
    if not confirm_outcomes:
        return False
    data = json.loads(output_json)
    decisions = data.get("decisions") if isinstance(data, dict) else None
    if isinstance(decisions, dict):
        decisions = decisions.get("decisions")
    if not isinstance(decisions, list):
        raise ValueError("output has no decisions to confirm")
    return any(d.get("outcome") in confirm_outcomes for d in decisions)
