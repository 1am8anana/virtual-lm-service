import asyncio
import json

import httpx2
import pytest

from service_builder import worker_client
from service_builder.worker_client import WorkerClient

pytestmark = pytest.mark.anyio

SCHEMA = {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]}


def completion(text: str, finish_reason: str = "stop") -> httpx2.Response:
    return httpx2.Response(200, json={"choices": [{"message": {"content": text}, "finish_reason": finish_reason}]})


def client_that_answers(handler, slots: int = 1, time_limit_seconds: float = 5.0) -> WorkerClient:
    return WorkerClient(
        url="http://worker.test",
        slots=slots,
        time_limit_seconds=time_limit_seconds,
        transport=httpx2.MockTransport(handler),
    )


async def test_one_request_carries_the_instruction_the_request_and_the_schema():
    seen = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append((request.url.path, json.loads(request.content)))
        return completion('{"summary": "ok"}')

    reply = await client_that_answers(handler).ask("Summarize the ticket.", '{"body": "Hello"}', SCHEMA)

    path, body = seen[0]
    assert path == "/v1/chat/completions"
    assert body["messages"] == [
        {"role": "system", "content": "Summarize the ticket."},
        {"role": "user", "content": '{"body": "Hello"}'},
    ]
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["schema"] == SCHEMA
    assert reply.outcome == worker_client.ANSWERED
    assert reply.text == '{"summary": "ok"}'


async def test_an_error_in_place_of_an_answer_is_not_reached():
    reply = await client_that_answers(lambda request: httpx2.Response(503, text="Loading model")).ask("i", "{}", SCHEMA)
    assert reply.outcome == worker_client.NOT_REACHED
    assert "503" in reply.detail


async def test_no_connection_is_not_reached():
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("connection refused")

    reply = await client_that_answers(handler).ask("i", "{}", SCHEMA)
    assert reply.outcome == worker_client.NOT_REACHED
    assert "no connection" in reply.detail


async def test_something_that_is_not_an_answer_is_not_reached():
    reply = await client_that_answers(lambda request: httpx2.Response(200, json={"hello": "world"})).ask("i", "{}", SCHEMA)
    assert reply.outcome == worker_client.NOT_REACHED


async def test_an_answer_that_stopped_at_the_token_limit_is_cut_off():
    reply = await client_that_answers(lambda request: completion('{"summary": "The cust', "length")).ask("i", "{}", SCHEMA)
    assert reply.outcome == worker_client.CUT_OFF


async def test_an_answer_that_takes_longer_than_the_time_limit_is_too_late():
    async def handler(request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(1.0)
        return completion("{}")

    reply = await client_that_answers(handler, time_limit_seconds=0.05).ask("i", "{}", SCHEMA)
    assert reply.outcome == worker_client.TOO_LATE


async def test_the_line_lets_through_one_request_at_a_time_in_the_order_they_came():
    events = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        who = json.loads(request.content)["messages"][1]["content"]
        events.append(f"{who} begins")
        await asyncio.sleep(0.05)
        events.append(f"{who} ends")
        return completion("{}")

    client = client_that_answers(handler, slots=1)
    await asyncio.gather(
        client.ask("i", "first", SCHEMA),
        client.ask("i", "second", SCHEMA),
        client.ask("i", "third", SCHEMA),
    )

    assert events == [
        "first begins",
        "first ends",
        "second begins",
        "second ends",
        "third begins",
        "third ends",
    ]


async def test_two_slots_let_two_requests_through_at_once():
    events = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        who = json.loads(request.content)["messages"][1]["content"]
        events.append(f"{who} begins")
        await asyncio.sleep(0.05)
        events.append(f"{who} ends")
        return completion("{}")

    client = client_that_answers(handler, slots=2)
    await asyncio.gather(client.ask("i", "first", SCHEMA), client.ask("i", "second", SCHEMA))

    assert events[:2] == ["first begins", "second begins"]


async def test_waiting_in_the_line_does_not_count_towards_the_time_limit():
    async def handler(request: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(0.15)
        return completion("{}")

    client = client_that_answers(handler, slots=1, time_limit_seconds=0.25)
    replies = await asyncio.gather(
        client.ask("i", "first", SCHEMA),
        client.ask("i", "second", SCHEMA),
        client.ask("i", "third", SCHEMA),
    )

    assert [reply.outcome for reply in replies] == [worker_client.ANSWERED] * 3
