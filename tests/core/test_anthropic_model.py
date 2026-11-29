"""AnthropicModel's mapping from SDK responses and errors to the repo's
contracts. The SDK client is a stub, so these check our mapping only; the
live test in tests/live checks the real call shape."""

from collections import deque
from dataclasses import replace
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from pydantic import BaseModel

from agentic_patterns.core.anthropic_model import AnthropicModel, StageSettings
from agentic_patterns.core.model import ModelCallError
from agentic_patterns.core.stages import Escalate


class Answer(BaseModel):
    outcome: str


class StubClient:
    """Records each parse() call and returns or raises what it was given."""

    def __init__(self, result=None, error=None):
        self.kwargs: list[dict] = []
        self._result, self._error = result, error
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kwargs):
        self.kwargs.append(kwargs)
        if self._error:
            raise self._error
        return self._result


def response(stop_reason="end_turn", parsed=None, category=None):
    return SimpleNamespace(
        stop_reason=stop_reason,
        parsed_output=parsed,
        stop_details=SimpleNamespace(category=category) if category else None,
        usage=SimpleNamespace(input_tokens=11, output_tokens=7),
        model="claude-opus-5-5",
        _request_id="req_1",
    )


def status_error(cls, code):
    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return cls("boom", response=httpx2.Response(code, request=req, headers={"request-id": "req_err"}), body=None)


def test_returns_the_parsed_output_and_records_the_call():
    client = StubClient(response(parsed=Answer(outcome="approve")))
    model = AnthropicModel(client=client)
    assert model.structured("judge", "decide", Answer) == Answer(outcome="approve")
    rec = model.calls[0]
    assert (rec.stage, rec.request_id, rec.stop_reason, rec.input_tokens, rec.output_tokens) == (
        "judge",
        "req_1",
        "end_turn",
        11,
        7,
    )


def test_sends_the_schema_prompt_and_server_side_fallbacks():
    client = StubClient(response(parsed=Answer(outcome="approve")))
    AnthropicModel(client=client).structured("judge", "decide this", Answer)
    kw = client.kwargs[0]
    assert kw["output_format"] is Answer
    assert kw["messages"] == [{"role": "user", "content": "decide this"}]
    assert kw["fallbacks"] == "default"
    assert kw["betas"] == ["server-side-fallback-2026-07-01"]


def test_uses_per_stage_model_and_effort_with_a_default():
    client = StubClient(response(parsed=Answer(outcome="x")))
    model = AnthropicModel(
        client=client,
        settings={"route": StageSettings(model="claude-haiku-5-5", effort="low", max_tokens=1024, fallbacks=False)},
    )
    model.structured("route", "p", Answer)
    model.structured("judge", "p", Answer)
    route, judge = client.kwargs
    assert (route["model"], route["output_config"], route["max_tokens"]) == (
        "claude-haiku-5-5",
        {"effort": "low"},
        1024,
    )
    assert (judge["model"], judge["output_config"]) == ("claude-opus-5-5", {"effort": "high"})


def test_a_refusal_escalates_to_a_person():
    client = StubClient(response(stop_reason="refusal", category="cyber"))
    with pytest.raises(Escalate) as e:
        AnthropicModel(client=client).structured("judge", "p", Answer)
    assert e.value.reason == "MODEL_REFUSED"
    assert "cyber" in e.value.detail


def test_truncated_output_is_a_non_retryable_failure():
    client = StubClient(response(stop_reason="max_tokens"))
    with pytest.raises(ModelCallError) as e:
        AnthropicModel(client=client).structured("judge", "p", Answer)
    assert e.value.retryable is False


@pytest.mark.parametrize(
    ("cls", "code", "retryable"),
    [
        (anthropic.BadRequestError, 400, False),
        (anthropic.AuthenticationError, 401, False),
        (anthropic.NotFoundError, 404, False),
        (anthropic.PermissionDeniedError, 403, False),
        (anthropic.UnprocessableEntityError, 422, False),
        (anthropic.APIStatusError, 408, True),
        (anthropic.ConflictError, 409, True),
        (anthropic.RateLimitError, 429, True),
        (anthropic.InternalServerError, 500, True),
        (anthropic.InternalServerError, 503, True),
        (anthropic.InternalServerError, 529, True),
    ],
)
def test_api_errors_say_whether_a_retry_can_help(cls, code, retryable):
    client = StubClient(error=status_error(cls, code))
    with pytest.raises(ModelCallError) as e:
        AnthropicModel(client=client).structured("judge", "p", Answer)
    assert e.value.retryable is retryable


def test_a_connection_error_is_retryable():
    err = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
    with pytest.raises(ModelCallError) as e:
        AnthropicModel(client=StubClient(error=err)).structured("judge", "p", Answer)
    assert e.value.retryable is True


def test_a_stage_without_server_side_fallbacks_sends_neither_the_beta_nor_the_parameter():
    # Claude Haiku 5.5 has no server-side fallback; a fallbacks list returns a 400.
    client = StubClient(response(parsed=Answer(outcome="x")))
    model = AnthropicModel(client=client, default=StageSettings(model="claude-haiku-5-5", fallbacks=False))
    model.structured("route", "p", Answer)
    assert "fallbacks" not in client.kwargs[0]
    assert "betas" not in client.kwargs[0]


def test_an_api_error_carries_the_request_id():
    client = StubClient(error=status_error(anthropic.BadRequestError, 400))
    with pytest.raises(ModelCallError, match="req_err"):
        AnthropicModel(client=client).structured("judge", "p", Answer)


def test_each_call_is_logged_with_its_cost(caplog):
    import logging

    client = StubClient(response(parsed=Answer(outcome="x")))
    with caplog.at_level(logging.INFO, logger="agentic_patterns.core.anthropic_model"):
        AnthropicModel(client=client).structured("judge", "p", Answer)
    assert "stage=judge" in caplog.text and "request_id=req_1" in caplog.text and "output_tokens=7" in caplog.text


def test_a_normal_finish_without_parsed_output_is_a_non_retryable_failure():
    client = StubClient(response(stop_reason="end_turn", parsed=None))
    with pytest.raises(ModelCallError, match="no parsed output") as e:
        AnthropicModel(client=client).structured("judge", "p", Answer)
    assert e.value.retryable is False


def test_a_timeout_is_retryable():
    err = anthropic.APITimeoutError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
    with pytest.raises(ModelCallError) as e:
        AnthropicModel(client=StubClient(error=err)).structured("judge", "p", Answer)
    assert e.value.retryable is True


def test_any_other_sdk_error_is_a_non_retryable_failure():
    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    err = anthropic.APIResponseValidationError(response=httpx2.Response(200, request=req), body=None)
    with pytest.raises(ModelCallError, match="judge") as e:
        AnthropicModel(client=StubClient(error=err)).structured("judge", "p", Answer)
    assert e.value.retryable is False


def test_a_refusal_without_a_category_still_escalates_and_is_recorded():
    model = AnthropicModel(client=StubClient(response(stop_reason="refusal")))
    with pytest.raises(Escalate, match="category: None"):
        model.structured("judge", "p", Answer)
    assert model.calls[0].stop_reason == "refusal"


def test_the_log_line_describes_this_call_when_another_call_records_at_the_same_time(caplog):
    import logging

    class Interleaved(deque):
        """Another thread's call lands right after ours, as on a shared Temporal worker."""

        def append(self, rec):
            super().append(rec)
            super().append(replace(rec, stage="other", request_id="req_other"))

    model = AnthropicModel(client=StubClient(response(parsed=Answer(outcome="x"))), calls=Interleaved())
    with caplog.at_level(logging.INFO, logger="agentic_patterns.core.anthropic_model"):
        model.structured("judge", "p", Answer)
    assert "stage=judge" in caplog.text and "request_id=req_1" in caplog.text
    assert "req_other" not in caplog.text
