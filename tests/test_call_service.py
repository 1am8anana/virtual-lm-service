import pytest

from service_builder import run_a_service, worker_client
from service_builder.failure import Failure
from service_builder.refusal import (
    CALL_CARRIES_SOMETHING_UNACCEPTABLE,
    SERVICE_LACKS_SOMETHING,
    STATUS_DOES_NOT_ALLOW,
)
from service_builder.worker_client import WorkerReply
from tests.conftest import DRAFT, RELEASED, RETIRED, SUMMARY, TICKET, start_steering_run
from tests.stand_ins import answered

pytestmark = pytest.mark.anyio

INSTRUCTION = "Summarize the ticket in one sentence."


async def test_flow_a8_a_draft_answers_with_its_status_and_the_response(operations, worker):
    operations.write_instruction(DRAFT, INSTRUCTION)
    worker.will_reply(answered(SUMMARY))

    outcome = await operations.call_service(DRAFT, TICKET)

    assert outcome == {"service": DRAFT, "status": "drafted", "response": SUMMARY}
    assert worker.asked[0]["instruction"] == INSTRUCTION
    assert worker.asked[0]["response_schema"]["required"] == ["summary"]


async def test_a_released_service_answers_and_says_that_it_is_released(operations, worker):
    operations.write_instruction(DRAFT, INSTRUCTION)
    operations.release(DRAFT)
    worker.will_reply(answered(SUMMARY))

    outcome = await operations.call_service(DRAFT, TICKET)

    assert outcome["status"] == "released"


async def test_a_service_answers_while_a_run_is_going_on_it(operations, worker, store):
    operations.write_instruction(DRAFT, INSTRUCTION)
    start_steering_run(store, DRAFT, "running")
    worker.will_reply(answered(SUMMARY))

    outcome = await operations.call_service(DRAFT, TICKET)

    assert outcome["response"] == SUMMARY


async def test_a_refused_call_never_reaches_the_worker(operations, worker):
    assert (await operations.call_service(RETIRED, TICKET)).check == STATUS_DOES_NOT_ALLOW
    assert (await operations.call_service(DRAFT, TICKET)).check == SERVICE_LACKS_SOMETHING
    assert (await operations.call_service(RELEASED, TICKET)).check == SERVICE_LACKS_SOMETHING
    operations.write_instruction(DRAFT, INSTRUCTION)
    assert (await operations.call_service(DRAFT, {"subject": "No body"})).check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert worker.asked == []


async def test_a_worker_that_is_not_reached_is_told_to_the_caller(operations, worker):
    operations.write_instruction(DRAFT, INSTRUCTION)
    worker.will_reply(WorkerReply(worker_client.NOT_REACHED, detail="There is no connection to the worker."))

    outcome = await operations.call_service(DRAFT, TICKET)

    assert isinstance(outcome, Failure)
    assert outcome.failure == run_a_service.WORKER_NOT_REACHED
    assert set(outcome.as_data()) == {"failed", "failure", "what", "why", "next_step"}


async def test_an_answer_that_does_not_fit_is_never_passed_on(operations, worker):
    operations.write_instruction(DRAFT, INSTRUCTION)
    worker.will_reply(answered({"title": "Not what was asked"}))

    outcome = await operations.call_service(DRAFT, TICKET)

    assert outcome.failure == run_a_service.NO_USABLE_ANSWER
    assert "`summary` is missing" in outcome.why
    assert "Not what was asked" not in outcome.as_text()


async def test_a_call_stores_nothing(operations, worker, store):
    operations.write_instruction(DRAFT, INSTRUCTION)
    before = list(store.db.iterdump())
    worker.will_reply(answered(SUMMARY))

    await operations.call_service(DRAFT, TICKET)

    assert list(store.db.iterdump()) == before
