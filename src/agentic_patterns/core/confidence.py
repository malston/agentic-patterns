"""Confidence computed in code from the evidence, never reported by a model.

A model's own number clusters in a narrow band whatever the real certainty,
and it cannot be traced to the words. These functions can.
"""


def agreement(agree: int, disagree: int, min_sources: int = 2) -> float:
    """Share of sources that agree, scaled down when there are too few."""
    total = agree + disagree
    if total == 0:
        return 0.0
    share = agree / total
    support = min(agree, min_sources) / min_sources
    return round(share * support, 4)


def weakest(scores: dict[str, float]) -> tuple[str, float]:
    """A set is only as strong as its weakest required part."""
    key = min(scores, key=lambda k: scores[k])
    return key, scores[key]
