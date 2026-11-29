"""CaseWorkflow: walk a case's stages as activities, then wait for a person
when the run escalates or the result needs confirmation."""

from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ApplicationError

with workflow.unsafe.imports_passed_through():
    from .messages import CaseInput, CaseResult, Review, StageCall, StageReturn
    from .rules import needs_confirmation

STAGE_TIMEOUT = timedelta(minutes=5)
STAGE_RETRY = RetryPolicy(
    maximum_attempts=3, non_retryable_error_types=["ContractMismatch", "UnknownStage", "UnknownCase"]
)


@workflow.defn(name="CaseWorkflow")
class CaseWorkflow:
    def __init__(self) -> None:
        self._review: Review | None = None
        self._waiting_for: str | None = None

    @workflow.signal
    def review(self, decision: Review) -> None:
        # Only a person who can see what the workflow waits on may decide. A signal
        # sent before the wait starts is ignored. The first decision wins.
        if self._waiting_for is not None and self._review is None:
            self._review = decision

    @workflow.query
    def waiting_for(self) -> str | None:
        return self._waiting_for

    @workflow.run
    async def run(self, inp: CaseInput) -> CaseResult:
        names: list[str] = await workflow.execute_activity(
            "stage_names",
            inp.case,
            start_to_close_timeout=STAGE_TIMEOUT,
            retry_policy=STAGE_RETRY,
            result_type=list[str],
        )
        payload = inp.request_json
        for name in names:
            ret: StageReturn = await workflow.execute_activity(
                "run_stage",
                StageCall(case=inp.case, stage=name, request_id=inp.request_id, payload_json=payload),
                start_to_close_timeout=STAGE_TIMEOUT,
                retry_policy=STAGE_RETRY,
                result_type=StageReturn,
            )
            if ret.escalation_json is not None:
                return await self._wait("escalation", inp, escalation_json=ret.escalation_json)
            assert ret.payload_json is not None
            payload = ret.payload_json
        try:
            confirm = needs_confirmation(payload, inp.confirm_outcomes)
        except ValueError as e:
            # A config bug. Fail the workflow instead of retrying the task forever.
            raise ApplicationError(str(e), type="UnknownOutputShape", non_retryable=True) from e
        if confirm:
            return await self._wait("confirmation", inp, output_json=payload)
        return CaseResult(status="completed", output_json=payload)

    async def _wait(
        self, what: str, inp: CaseInput, output_json: str | None = None, escalation_json: str | None = None
    ) -> CaseResult:
        self._waiting_for = what
        try:
            await workflow.wait_condition(
                lambda: self._review is not None, timeout=timedelta(seconds=inp.review_timeout_seconds)
            )
        except TimeoutError:
            return CaseResult("review_timed_out", output_json, escalation_json, None, what)
        finally:
            self._waiting_for = None
        return CaseResult("reviewed", output_json, escalation_json, self._review, what)
