"""Stage types. A stage is plain code or a model call, with a typed contract
in and out. The pipeline checks both types at every edge."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel

from agentic_patterns.core.contracts import Quote
from agentic_patterns.core.model import ModelClient


class Escalate(Exception):
    """Raised by a stage to end the run with an Escalation, not a crash.

    Use it for "this case needs a person". Use a normal exception for bugs.
    """

    def __init__(self, reason: str, detail: str = "", evidence: list[Quote] | None = None):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail
        self.evidence = evidence or []


class Stage(ABC):
    name: str
    input_type: type[BaseModel]
    output_type: type[BaseModel]
    kind: Literal["code", "model"]

    @abstractmethod
    def run(self, value: BaseModel) -> BaseModel: ...


@dataclass
class CodeStage(Stage):
    """Plain code: no model, no plan. Use it for compare, score, route and
    every translator. The result can be repeated and traced to source words."""

    name: str
    input_type: type[BaseModel]
    output_type: type[BaseModel]
    fn: Callable[[BaseModel], BaseModel]
    kind: Literal["code", "model"] = "code"

    def run(self, value: BaseModel) -> BaseModel:
        return self.fn(value)


@dataclass
class ModelStage(Stage):
    """One structured model call. `prompt` builds the prompt from the input.

        `schema` is what the model returns. `merge` is code that joins the input
        and the model's answer into the output contract, so the model never has to
        echo its input back. `when` and `otherwise` let a cheap code path skip
    the model for most items. `tools` is the stage's grant. A real tool-using stage would run a
        Plan-Execute loop and plan.validate_plan would gate it. Most stages in
        these skeletons make one call and need no plan.
    """

    name: str
    input_type: type[BaseModel]
    output_type: type[BaseModel]
    model: ModelClient
    prompt: Callable[[BaseModel], str]
    schema: type[BaseModel] | None = None  # what the model returns; defaults to output_type
    merge: Callable[[BaseModel, BaseModel], BaseModel] | None = None  # code joins input and model output
    when: Callable[[BaseModel], bool] | None = None  # call the model only when this is true
    otherwise: Callable[[BaseModel], BaseModel] | None = None  # code path when `when` is false
    tools: set[str] = field(default_factory=set)
    kind: Literal["code", "model"] = "model"

    def run(self, value: BaseModel) -> BaseModel:
        if self.when is not None and not self.when(value):
            if self.otherwise is None:
                raise ValueError(f"{self.name}: `when` is false and there is no `otherwise`")
            return self.otherwise(value)
        out = self.model.structured(self.name, self.prompt(value), self.schema or self.output_type)
        return self.merge(value, out) if self.merge else out
