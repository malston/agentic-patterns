"""Activities: run one named stage of one case's pipeline.

The worker builds each case's Pipeline once, with the model client it should
use, and hands the registry to StageActivities. Code stages and model stages
both run here. Temporal retries an activity that fails, which is where a
flaky model call belongs. An Escalate is a normal return, not a failure.
"""

import asyncio
from collections.abc import Mapping

from temporalio import activity
from temporalio.exceptions import ApplicationError

from agentic_patterns.core.contracts import Escalation
from agentic_patterns.core.model import ModelCallError
from agentic_patterns.core.pipeline import Pipeline
from agentic_patterns.core.stages import Escalate

from .messages import StageCall, StageReturn


class StageActivities:
    def __init__(self, pipelines: Mapping[str, Pipeline]) -> None:
        self.pipelines = dict(pipelines)

    @activity.defn(name="stage_names")
    async def stage_names(self, case: str) -> list[str]:
        return [s.name for s in self._pipeline(case).stages]

    @activity.defn(name="run_stage")
    async def run_stage(self, call: StageCall) -> StageReturn:
        stage = next((s for s in self._pipeline(call.case).stages if s.name == call.stage), None)
        if stage is None:
            raise ApplicationError(f"unknown stage {call.stage}", type="UnknownStage", non_retryable=True)
        value = stage.input_type.model_validate_json(call.payload_json)
        try:
            # Stages and model clients are synchronous. A thread keeps a slow model
            # call from stalling the worker's event loop and its heartbeats.
            out = await asyncio.to_thread(stage.run, value)
        except Escalate as e:
            esc = Escalation(
                request_id=call.request_id, stage=stage.name, reason=e.reason, detail=e.detail, evidence=e.evidence
            )
            return StageReturn(escalation_json=esc.model_dump_json())
        except ModelCallError as e:
            # The client says whether a retry can help. Temporal owns the retries.
            kind = "ModelCallRetryable" if e.retryable else "ModelCallFailed"
            raise ApplicationError(str(e), type=kind, non_retryable=not e.retryable) from e
        if not isinstance(out, stage.output_type):
            # A contract mismatch is a bug. Retrying cannot fix it.
            raise ApplicationError(
                f"{stage.name} returned {type(out).__name__}", type="ContractMismatch", non_retryable=True
            )
        return StageReturn(payload_json=out.model_dump_json())

    def _pipeline(self, case: str) -> Pipeline:
        if case not in self.pipelines:
            raise ApplicationError(f"unknown case {case}", type="UnknownCase", non_retryable=True)
        return self.pipelines[case]
