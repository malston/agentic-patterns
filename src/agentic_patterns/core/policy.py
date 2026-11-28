"""Load a case's policy file. Thresholds, rules and weights are owner-edited
data, not code constants."""

import tomllib
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

P = TypeVar("P", bound=BaseModel)


def load_policy(path: Path, schema: type[P]) -> P:
    with path.open("rb") as fh:
        return schema.model_validate(tomllib.load(fh))
