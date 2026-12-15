import asyncio
import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from service_builder import claude_api_client
from service_builder.claude_api_client import ClaudeApiClient, Given, Limits

pytestmark = pytest.mark.anyio

SCHEMA = {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"], "additionalProperties": False}
REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
LIMITS = Limits(seconds=110.0, tokens=16000)
GIVEN = Given([{"standard": "มาตรฐาน"}], {"question": "ถามอะไร"})
KEPT = {"type": "ephemeral", "ttl": "1h"}


class FakeStream:
    def __init__(self, outcome, seconds_it_takes: float):
        self.outcome = outcome
        self.seconds_it_takes = seconds_it_takes
        self.closed = False

    async def __aenter__(self):
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self

    async def __aexit__(self, *error):
        self.closed = True

    async def get_final_message(self):
        await asyncio.sleep(self.seconds_it_takes)
        return self.outcome


class FakeMessages:
    def __init__(self, outcome, seconds_it_takes: float = 0.0):
        self.outcome = outcome
        self.seconds_it_takes = seconds_it_takes
        self.sent = []
        self.streams = []

    def stream(self, **arguments):
        self.sent.append(arguments)
        self.streams.append(FakeStream(self.outcome, self.seconds_it_takes))
        return self.streams[-1]


def message(stop_reason: str, text: str = '{"word": "hello"}') -> SimpleNamespace:
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
        usage=SimpleNamespace(
            input_tokens=120, cache_creation_input_tokens=900, cache_read_input_tokens=None, output_tokens=30
        ),
    )


def client_that_gets(outcome, seconds_it_takes: float = 0.0) -> tuple[ClaudeApiClient, FakeMessages]:
    messages = FakeMessages(outcome, seconds_it_takes)
    return ClaudeApiClient(client=SimpleNamespace(messages=messages)), messages


async def ask(client: ClaudeApiClient, limits: Limits = LIMITS, given: Given = GIVEN):
    return await client.ask("reviewer", "claude-opus-5-5", "The rules.", given, SCHEMA, limits)


def blocks_of(messages: FakeMessages) -> list[dict]:
    return messages.sent[0]["messages"][0]["content"]


async def test_one_call_carries_the_model_the_rules_what_is_given_and_the_answer_schema():
    client, messages = client_that_gets(message("end_turn"))

    reply = await ask(client)

    sent = messages.sent[0]
    assert sent["model"] == "claude-opus-5-5"
    assert sent["system"] == "The rules."
    assert [json.loads(block["text"]) for block in blocks_of(messages)] == [
        {"standard": "มาตรฐาน"},
        {"question": "ถามอะไร"},
    ]
    assert "ถามอะไร" in blocks_of(messages)[1]["text"]
    assert sent["output_config"] == {"format": {"type": "json_schema", "schema": SCHEMA}}
    assert sent["max_tokens"] == 16000
    assert reply.outcome == claude_api_client.ENDED_NORMALLY
    assert reply.text == '{"word": "hello"}'


@pytest.mark.parametrize(
    "stop_reason, outcome",
    [
        ("end_turn", claude_api_client.ENDED_NORMALLY),
        ("max_tokens", claude_api_client.CUT_OFF),
        ("refusal", claude_api_client.REFUSED),
        ("pause_turn", claude_api_client.CUT_OFF),
    ],
)
async def test_how_the_call_ended_is_told_apart(stop_reason, outcome):
    client, _ = client_that_gets(message(stop_reason))
    assert (await ask(client)).outcome == outcome


@pytest.mark.parametrize(
    "error",
    [
        anthropic.APITimeoutError(request=REQUEST),
        anthropic.APIConnectionError(request=REQUEST),
        anthropic.APIStatusError("Overloaded", response=httpx2.Response(529, request=REQUEST), body=None),
        anthropic.APIStatusError("Invalid key", response=httpx2.Response(401, request=REQUEST), body=None),
    ],
)
async def test_no_answer_is_not_reached(error):
    client, _ = client_that_gets(error)
    reply = await ask(client)
    assert reply.outcome == claude_api_client.NOT_REACHED
    assert reply.detail


async def test_without_a_key_nothing_is_sent(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    reply = await ask(ClaudeApiClient())
    assert reply.outcome == claude_api_client.NOT_REACHED
    assert reply.detail == "The Claude API key is not set on the server."


async def test_a_call_may_write_as_many_tokens_as_its_limits_say():
    client, messages = client_that_gets(message("end_turn"))

    await ask(client, Limits(seconds=600.0, tokens=64000))

    assert messages.sent[0]["max_tokens"] == 64000


async def test_an_answer_that_takes_longer_than_the_time_limit_is_not_reached_and_the_call_is_closed():
    client, messages = client_that_gets(message("end_turn"), seconds_it_takes=5.0)

    reply = await ask(client, Limits(seconds=0.05, tokens=16000))

    assert reply.outcome == claude_api_client.NOT_REACHED
    assert reply.detail == "The Claude API did not answer within the time limit."
    assert messages.streams[0].closed


async def test_an_answer_inside_the_time_limit_is_read_to_its_end():
    client, messages = client_that_gets(message("end_turn"), seconds_it_takes=0.05)

    reply = await ask(client, Limits(seconds=5.0, tokens=16000))

    assert reply.outcome == claude_api_client.ENDED_NORMALLY
    assert reply.text == '{"word": "hello"}'


async def test_what_later_calls_send_again_is_kept_for_an_hour_and_what_only_this_call_sends_is_not():
    client, messages = client_that_gets(message("end_turn"))

    await ask(client)

    again, only_now = blocks_of(messages)
    assert again["cache_control"] == KEPT
    assert "cache_control" not in only_now


async def test_of_many_parts_that_come_again_the_first_and_the_last_are_marked():
    client, messages = client_that_gets(message("end_turn"))
    parts = [{"service": 1}, {"baseline": 2}, {"round_1": 3}, {"round_2": 4}]

    await ask(client, given=Given(parts, {"this_round": 5}))

    marked = ["cache_control" in block for block in blocks_of(messages)]
    assert marked == [True, False, False, True, False]


async def test_a_call_with_nothing_that_comes_again_marks_nothing():
    client, messages = client_that_gets(message("end_turn"))

    await ask(client, given=Given(in_this_call_only={"question": "ถามอะไร"}))

    assert blocks_of(messages) == [{"type": "text", "text": json.dumps({"question": "ถามอะไร"}, ensure_ascii=False, indent=2)}]


async def test_the_log_says_how_many_tokens_were_written_to_the_cache_and_read_from_it(caplog):
    client, _ = client_that_gets(message("end_turn"))

    with caplog.at_level("INFO"):
        await ask(client)

    assert "120 tokens in, 900 more written to the cache, 0 more read from the cache, 30 tokens out" in caplog.text
