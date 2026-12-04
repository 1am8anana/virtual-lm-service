import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from service_builder import claude_api_client
from service_builder.claude_api_client import ClaudeApiClient

pytestmark = pytest.mark.anyio

SCHEMA = {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"], "additionalProperties": False}
REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


class FakeMessages:
    def __init__(self, outcome):
        self.outcome = outcome
        self.sent = []

    async def create(self, **arguments):
        self.sent.append(arguments)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def message(stop_reason: str, text: str = '{"word": "hello"}') -> SimpleNamespace:
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
        usage=SimpleNamespace(input_tokens=120, output_tokens=30),
    )


def client_that_gets(outcome) -> tuple[ClaudeApiClient, FakeMessages]:
    messages = FakeMessages(outcome)
    return ClaudeApiClient(110.0, client=SimpleNamespace(messages=messages)), messages


async def ask(client: ClaudeApiClient):
    return await client.ask("reviewer", "claude-opus-5-5", "The rules.", {"question": "ถามอะไร"}, SCHEMA)


async def test_one_call_carries_the_model_the_rules_what_is_given_and_the_answer_schema():
    client, messages = client_that_gets(message("end_turn"))

    reply = await ask(client)

    sent = messages.sent[0]
    assert sent["model"] == "claude-opus-5-5"
    assert sent["system"] == "The rules."
    assert json.loads(sent["messages"][0]["content"]) == {"question": "ถามอะไร"}
    assert "ถามอะไร" in sent["messages"][0]["content"]
    assert sent["output_config"] == {"format": {"type": "json_schema", "schema": SCHEMA}}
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
    reply = await ask(ClaudeApiClient(110.0))
    assert reply.outcome == claude_api_client.NOT_REACHED
    assert reply.detail == "The Claude API key is not set on the server."
