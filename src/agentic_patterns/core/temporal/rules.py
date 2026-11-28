"""Pure helpers the workflow calls. Kept free of Temporal and I/O so they
are deterministic and testable offline."""

import json


def needs_confirmation(output_json: str, confirm_outcomes: list[str]) -> bool:
    """True when any decision in a DecisionSet output has an outcome a person
    must confirm, such as approve_suggested in suggest mode."""
    if not confirm_outcomes:
        return False
    data = json.loads(output_json)
    return any(d.get("outcome") in confirm_outcomes for d in data.get("decisions", []))
