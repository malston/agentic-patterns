"""Replay past labelled cases through the scoring code before a threshold change.

Features are recorded with each case, so a replay costs no model calls and
gives the same answer every time. It calls the same assess() as the live route.
"""

from dataclasses import dataclass

from .contracts import Featured, FraudPolicy
from .decide import assess


@dataclass
class ReplayResult:
    caught: int
    missed: int
    false_holds: int
    good_released: int


def replay(policy: FraudPolicy, cases: list[tuple[Featured, bool]]) -> ReplayResult:
    r = ReplayResult(0, 0, 0, 0)
    for featured, is_fraud in cases:
        held = assess(policy, featured)[0] is not None
        if is_fraud and held:
            r.caught += 1
        elif is_fraud:
            r.missed += 1
        elif held:
            r.false_holds += 1
        else:
            r.good_released += 1
    return r
