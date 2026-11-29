"""A straight-line pipeline runner with three end states.

A run ends in one of:
  completed  -- the last stage's output (a ValidatedBrief or a DecisionSet)
  escalated  -- an Escalation with a reason code, written out like a result
A bug still raises. A contract mismatch between stages is a bug.

agent-pipeline wires its stages with LangGraph. This runner is plain Python so
the skeletons run with one dependency. Swap in a graph when a case needs
branches or checkpoints.
"""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel

from agentic_patterns.core.contracts import Escalation
from agentic_patterns.core.stages import Escalate, Stage


class ContractMismatch(TypeError):
    pass


@dataclass
class StageRecord:
    stage: str
    kind: str
    output_type: str


@dataclass
class RunResult:
    status: Literal["completed", "escalated"]
    output: BaseModel | None = None
    escalation: Escalation | None = None
    trace: list[StageRecord] = field(default_factory=list)


@dataclass
class Pipeline:
    name: str
    stages: list[Stage]

    def __post_init__(self) -> None:
        for a, b in zip(self.stages, self.stages[1:], strict=False):
            if not issubclass(a.output_type, b.input_type):
                raise ContractMismatch(
                    f"{a.name} emits {a.output_type.__name__}, {b.name} takes {b.input_type.__name__}"
                )

    def run(self, request: BaseModel, request_id: str) -> RunResult:
        value = request
        trace: list[StageRecord] = []
        for stage in self.stages:
            if not isinstance(value, stage.input_type):
                raise ContractMismatch(f"{stage.name} got {type(value).__name__}")
            try:
                value = stage.run(value)
            except Escalate as e:
                esc = Escalation(
                    request_id=request_id,
                    stage=stage.name,
                    reason=e.reason,
                    detail=e.detail,
                    evidence=e.evidence,
                )
                trace.append(StageRecord(stage.name, stage.kind, "Escalation"))
                return RunResult("escalated", escalation=esc, trace=trace)
            if not isinstance(value, stage.output_type):
                raise ContractMismatch(
                    f"{stage.name} returned {type(value).__name__}, contract says {stage.output_type.__name__}"
                )
            trace.append(StageRecord(stage.name, stage.kind, type(value).__name__))
        return RunResult("completed", output=value, trace=trace)
