import pytest

from service_builder import run_a_service, worker_client
from service_builder.run_a_service import RunAService
from service_builder.worker_client import WorkerReply
from tests.stand_ins import answered

pytestmark = pytest.mark.anyio

INSTRUCTION = "Summarize the ticket in one sentence."
REQUEST = {"subject": "ใบแจ้งหนี้ซ้ำ", "body": "I was billed twice."}
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"],
    "additionalProperties": False,
}


async def run(worker, reply: WorkerReply):
    worker.will_reply(reply)
    return await RunAService(worker).run(INSTRUCTION, REQUEST, RESPONSE_SCHEMA)


async def test_the_worker_is_handed_the_instruction_the_request_and_the_response_schema(worker):
    await run(worker, answered({"summary": "Billed twice."}))
    asked = worker.asked[0]
    assert asked["instruction"] == INSTRUCTION
    assert asked["request_text"] == '{"subject": "ใบแจ้งหนี้ซ้ำ", "body": "I was billed twice."}'
    assert asked["response_schema"] == RESPONSE_SCHEMA


async def test_an_answer_that_fits_is_the_response(worker):
    answer = await run(worker, answered({"summary": "Billed twice."}))
    assert answer.response == {"summary": "Billed twice."}
    assert answer.failure is None


async def test_a_worker_that_is_not_reached_is_that_failure(worker):
    answer = await run(worker, WorkerReply(worker_client.NOT_REACHED, detail="There is no connection to the worker."))
    assert answer.failure == run_a_service.WORKER_NOT_REACHED
    assert answer.detail == "There is no connection to the worker."
    assert answer.response is None


@pytest.mark.parametrize(
    "reply, detail",
    [
        (WorkerReply(worker_client.TOO_LATE), "The answer did not come within the time limit."),
        (WorkerReply(worker_client.CUT_OFF, text='{"summary": "Bil'), "The answer was cut off before it was complete."),
        (WorkerReply(worker_client.ANSWERED, text="Sure! Here is the summary."), "The answer is not JSON."),
        (
            answered({"title": "Billed twice."}),
            "The answer does not fit the response schema: `summary` is missing; `title` is not one of the fields.",
        ),
    ],
)
async def test_no_usable_answer_says_what_was_wrong(worker, reply, detail):
    answer = await run(worker, reply)
    assert answer.failure == run_a_service.NO_USABLE_ANSWER
    assert answer.detail == detail
    assert answer.response is None


async def test_nothing_is_tried_a_second_time(worker):
    await run(worker, WorkerReply(worker_client.TOO_LATE))
    assert len(worker.asked) == 1
