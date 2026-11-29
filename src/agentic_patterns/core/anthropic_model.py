"""A ModelClient on the Anthropic Python SDK (Messages API structured outputs).

Install with the `anthropic` extra. The model fills one typed stage; code
decides. A refusal escalates to a person. Provider errors become
ModelCallError with `retryable` set. The Temporal runner reads it to decide
whether to retry; the plain runner lets the error propagate after the SDK's own
retries. Under Temporal, build it with max_retries=0 so only one layer retries.
"""

import logging
from collections import deque
from dataclasses import dataclass, field
from typing import Literal, TypeVar

import anthropic
from pydantic import BaseModel

from .model import ModelCallError
from .stages import Escalate

T = TypeVar("T", bound=BaseModel)
log = logging.getLogger(__name__)

FALLBACK_BETA = "server-side-fallback-2026-07-01"
RETRYABLE_STATUS = {408, 409, 429}  # the SDK's own retry set; 409 is a transient conflict

Effort = Literal["low", "medium", "high", "xhigh", "max"]


@dataclass(frozen=True)
class StageSettings:
    model: str = "claude-opus-5-5"
    effort: Effort = "high"  # set explicitly: Opus 5.5 defaults to medium
    max_tokens: int = 16000
    # Server-side refusal fallbacks. Turn off for models that have none, such as
    # Claude Haiku 5.5, where sending the parameter is a 400 or a no-op.
    fallbacks: bool = True


@dataclass(frozen=True)
class CallRecord:
    """What a call cost and how it ended. Kept so cost and refusals are visible."""

    stage: str
    model: str
    request_id: str | None
    stop_reason: str | None
    input_tokens: int
    output_tokens: int


@dataclass
class AnthropicModel:
    client: object | None = None  # an anthropic.Anthropic; injected in tests
    settings: dict[str, StageSettings] = field(default_factory=dict)
    default: StageSettings = field(default_factory=StageSettings)
    max_retries: int = 2
    timeout: float = 600.0
    calls: deque[CallRecord] = field(default_factory=lambda: deque(maxlen=1000))  # recent calls; the log has all

    def __post_init__(self) -> None:
        if self.client is None:
            self.client = anthropic.Anthropic(max_retries=self.max_retries, timeout=self.timeout)

    def structured(self, stage: str, prompt: str, schema: type[T]) -> T:
        s = self.settings.get(stage, self.default)
        extra = {}
        if s.fallbacks:  # on a refusal the API re-runs the request on a fallback model
            extra = {"betas": [FALLBACK_BETA], "fallbacks": "default"}
        try:
            resp = self.client.beta.messages.parse(
                model=s.model,
                max_tokens=s.max_tokens,
                messages=[{"role": "user", "content": prompt}],
                output_format=schema,
                output_config={"effort": s.effort},
                **extra,
            )
        except anthropic.APIStatusError as e:
            retryable = e.status_code in RETRYABLE_STATUS or e.status_code >= 500
            msg = f"{stage}: HTTP {e.status_code} (request_id={e.request_id}): {e.message}"
            raise ModelCallError(msg, retryable) from e
        except anthropic.APIConnectionError as e:
            raise ModelCallError(f"{stage}: connection failed: {e}", retryable=True) from e
        except anthropic.APIError as e:  # e.g. a response that fails SDK validation
            raise ModelCallError(f"{stage}: {type(e).__name__}: {e}", retryable=False) from e
        # Log from the local record: the worker shares this client across threads.
        r = CallRecord(
            stage=stage,
            model=resp.model,
            request_id=resp._request_id,
            stop_reason=resp.stop_reason,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
        )
        self.calls.append(r)
        log.info(
            "model call stage=%s model=%s request_id=%s stop_reason=%s input_tokens=%s output_tokens=%s",
            r.stage,
            r.model,
            r.request_id,
            r.stop_reason,
            r.input_tokens,
            r.output_tokens,
        )
        if resp.stop_reason == "refusal":
            category = resp.stop_details.category if resp.stop_details else None
            raise Escalate("MODEL_REFUSED", f"{stage}: the model declined (category: {category})")
        if resp.stop_reason == "max_tokens":
            raise ModelCallError(f"{stage}: output cut off at max_tokens={s.max_tokens}", retryable=False)
        if resp.parsed_output is None:
            raise ModelCallError(f"{stage}: no parsed output (stop_reason {resp.stop_reason})", retryable=False)
        return resp.parsed_output
