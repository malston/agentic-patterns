"""The one seam for the model.

Only ModelStage talks to a ModelClient. Code stages never see one, and
seams.assert_no_model_import checks that decision modules do not import this
file.
"""

from collections.abc import Callable
from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ModelClient(Protocol):
    def structured(self, stage: str, prompt: str, schema: type[T]) -> T:
        """Return one object of `schema`. A real client wraps a provider SDK."""
        ...


Responder = Callable[[str], BaseModel]


class FakeModel:
    """A keyless stand-in so every skeleton runs offline.

    `responses` maps a stage name to a function of the prompt. Every call is
    recorded, so tests can check which stages used the model and how often.
    """

    def __init__(self, responses: dict[str, Responder]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, str]] = []

    def structured(self, stage: str, prompt: str, schema: type[T]) -> T:
        self.calls.append((stage, prompt))
        if stage not in self.responses:
            raise KeyError(f"FakeModel has no response for stage '{stage}'")
        out = self.responses[stage](prompt)
        if not isinstance(out, schema):
            out = schema.model_validate(out.model_dump())
        return out
