"""Model cascade: run the cheap path on everything, the costly path on few.

The cut-off comes from labelled runs (pick_cutoff), not from a guess.
"""

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def cascade(
    item: T, cheap: Callable[[T], tuple[str, float]], costly: Callable[[T], str], cutoff: float
) -> tuple[str, str]:
    """Return (label, path). Path is 'cheap' or 'costly'."""
    label, score = cheap(item)
    if score >= cutoff:
        return label, "cheap"
    return costly(item), "costly"


def pick_cutoff(scored: list[tuple[float, bool]], target_accuracy: float) -> float | None:
    """Lowest cut-off whose accepted items meet the accuracy target.

    `scored` is (cheap score, cheap label was right) for labelled items.
    A lower cut-off sends more items down the cheap path, so it costs less.
    Returns None when no cut-off meets the target: keep everything costly.
    """
    for cut in sorted({s for s, _ in scored}):
        kept = [ok for s, ok in scored if s >= cut]
        if kept and sum(kept) / len(kept) >= target_accuracy:
            return cut
    return None
