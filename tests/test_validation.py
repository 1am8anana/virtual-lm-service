import asyncio

import pytest

from service_builder import worker_client
from service_builder.refusal import (
    NO_SUCH_SERVICE,
    RUN_IS_GOING,
    SERVICE_LACKS_SOMETHING,
    STATUS_DOES_NOT_ALLOW,
)
from service_builder.validation import THE_SERVER_RESTARTED, fields_that_differ
from service_builder.worker_client import WorkerReply
from tests.conftest import DRAFT, NOBODY, RELEASED, RETIRED, TICKET, build_operations
from tests.stand_ins import answered

pytestmark = pytest.mark.anyio

INSTRUCTION = "Summarize the ticket in one sentence."


def rows(count: int) -> list[dict]:
    return [
        {
            "input": {"subject": f"Subject {number}", "body": f"Body {number}"},
            "expected_output": {"summary": f"Summary {number}"},
        }
        for number in range(1, count + 1)
    ]


def count(store, table: str) -> int:
    return store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


@pytest.fixture
def ready(operations) -> str:
    operations.write_instruction(DRAFT, INSTRUCTION)
    operations.import_challenges(DRAFT, rows(3))
    return DRAFT


async def finish(operations) -> None:
    await asyncio.gather(*operations.validation.going)


async def test_flow_a4_every_challenge_is_answered_and_compared(operations, worker, ready):
    worker.will_reply(answered({"summary": "Summary 1"}))
    worker.will_reply(answered({"summary": "Something else"}))
    worker.will_reply(answered({"summary": "Summary 3"}))

    report = await operations.validate(ready, "exact_match")

    assert report["state"] == "finished"
    assert report["pass_criteria"] == "exact_match"
    assert report["instruction_tested"] == INSTRUCTION
    assert report["review_standard_used"] is None
    assert report["digest"] == {
        "passed": 2,
        "failed": 1,
        "total": 3,
        "failed_challenges": [{"number": 2, "why": "not_an_exact_match", "failed_fields": ["summary"]}],
        "standard_gaps": [],
    }
    assert report["results"] == [
        {
            "number": 1,
            "expected_output": {"summary": "Summary 1"},
            "answer": {"summary": "Summary 1"},
            "passed": True,
            "why": "exact_match",
            "fields_that_differ": [],
        },
        {
            "number": 2,
            "expected_output": {"summary": "Summary 2"},
            "answer": {"summary": "Something else"},
            "passed": False,
            "why": "not_an_exact_match",
            "fields_that_differ": ["summary"],
        },
        {
            "number": 3,
            "expected_output": {"summary": "Summary 3"},
            "answer": {"summary": "Summary 3"},
            "passed": True,
            "why": "exact_match",
            "fields_that_differ": [],
        },
    ]
    assert operations.read_validation_report(ready) == report


async def test_the_challenges_go_to_the_worker_one_after_another_in_their_order(operations, worker, ready):
    for number in [1, 2, 3]:
        worker.will_reply(answered({"summary": f"Summary {number}"}))

    await operations.validate(ready, "exact_match")

    assert [asked["request_text"] for asked in worker.asked] == [
        '{"subject": "Subject 1", "body": "Body 1"}',
        '{"subject": "Subject 2", "body": "Body 2"}',
        '{"subject": "Subject 3", "body": "Body 3"}',
    ]
    assert {asked["instruction"] for asked in worker.asked} == {INSTRUCTION}


@pytest.mark.parametrize(
    "bad_reply",
    [
        WorkerReply(worker_client.TOO_LATE),
        WorkerReply(worker_client.CUT_OFF, text='{"summary": "Summ'),
        WorkerReply(worker_client.ANSWERED, text="not json"),
        answered({"title": "does not fit"}),
    ],
)
async def test_one_bad_answer_fails_only_its_challenge(operations, worker, ready, bad_reply):
    worker.will_reply(answered({"summary": "Summary 1"}))
    worker.will_reply(bad_reply)
    worker.will_reply(answered({"summary": "Summary 3"}))

    report = await operations.validate(ready, "exact_match")

    assert report["state"] == "finished"
    assert report["digest"]["passed"] == 2
    assert report["results"][1] == {
        "number": 2,
        "expected_output": {"summary": "Summary 2"},
        "answer": None,
        "passed": False,
        "why": "no_usable_answer",
        "fields_that_differ": [],
    }


async def test_a_worker_that_cannot_be_reached_stops_the_validation(operations, worker, ready, store):
    worker.will_reply(answered({"summary": "Summary 1"}))
    worker.will_reply(WorkerReply(worker_client.NOT_REACHED, detail="There is no connection to the worker."))

    report = await operations.validate(ready, "exact_match")

    assert report["state"] == "stopped"
    assert report["stopped_because"] == "The worker could not be reached. There is no connection to the worker."
    assert "results" not in report
    assert count(store, "result") == 0
    assert len(worker.asked) == 2


async def test_a_long_validation_answers_still_running_and_goes_on_inside_the_server(store, checks, worker):
    operations = build_operations(store, worker, None, validate_wait_seconds=0.05)
    operations.write_instruction(DRAFT, INSTRUCTION)
    operations.import_challenges(DRAFT, rows(3))
    for number in [1, 2, 3]:
        worker.will_reply(answered({"summary": f"Summary {number}"}))
    worker.hold_every_answer()

    still_running = await operations.validate(DRAFT, "exact_match")

    assert still_running["state"] == "running"
    assert set(still_running) == {"name", "state", "pass_criteria", "started_at", "batches_done", "batches_total"}
    assert operations.read_validation_report(DRAFT) == still_running
    assert count(store, "result") == 0

    worker.let_the_answers_go()
    await finish(operations)

    report = operations.read_validation_report(DRAFT)
    assert report["state"] == "finished"
    assert report["digest"]["passed"] == 3
    assert count(store, "result") == 3


async def test_while_a_validation_runs_only_reads_and_use_are_allowed(store, checks, worker):
    operations = build_operations(store, worker, None, validate_wait_seconds=0.05)
    operations.write_instruction(DRAFT, INSTRUCTION)
    operations.import_challenges(DRAFT, rows(1))
    worker.will_reply(answered({"summary": "Summary 1"}))
    worker.hold_every_answer()
    await operations.validate(DRAFT, "exact_match")

    assert operations.write_instruction(DRAFT, "Another.").check == RUN_IS_GOING
    assert operations.import_challenges(DRAFT, rows(1)).check == RUN_IS_GOING
    assert operations.delete(DRAFT).check == RUN_IS_GOING
    assert (await operations.validate(DRAFT, "exact_match")).check == RUN_IS_GOING
    assert operations.read_instruction(DRAFT)["instruction"] == INSTRUCTION
    assert checks.check("call-service", DRAFT, carried=TICKET) is None

    worker.let_the_answers_go()
    await finish(operations)
    assert operations.write_instruction(DRAFT, "Another.")["instruction"] == "Another."


async def test_a_new_validation_takes_the_place_of_the_earlier_report(operations, worker, ready, store):
    for summary in ["Summary 1", "Summary 2", "Summary 3", "wrong", "wrong", "wrong"]:
        worker.will_reply(answered({"summary": summary}))

    first = await operations.validate(ready, "exact_match")
    second = await operations.validate(ready, "exact_match")

    assert first["digest"]["passed"] == 3
    assert second["digest"]["passed"] == 0
    assert count(store, "validation") == 1
    assert count(store, "result") == 3


async def test_the_report_keeps_its_own_copy_of_the_instruction(operations, worker, ready):
    for number in [1, 2, 3]:
        worker.will_reply(answered({"summary": f"Summary {number}"}))
    await operations.validate(ready, "exact_match")

    operations.write_instruction(ready, "A newer instruction.")

    assert operations.read_validation_report(ready)["instruction_tested"] == INSTRUCTION


async def test_a_restart_stops_a_running_validation_and_frees_the_service(store, checks, worker):
    operations = build_operations(store, worker, None, validate_wait_seconds=0.05)
    operations.write_instruction(DRAFT, INSTRUCTION)
    operations.import_challenges(DRAFT, rows(1))
    worker.will_reply(answered({"summary": "Summary 1"}))
    worker.hold_every_answer()
    await operations.validate(DRAFT, "exact_match")

    assert store.stop_running_validation_reports(THE_SERVER_RESTARTED) == 1

    report = operations.read_validation_report(DRAFT)
    assert report["state"] == "stopped"
    assert report["stopped_because"] == "The server restarted while the validation was running."
    assert not store.run_going(DRAFT)
    for task in operations.validation.going:
        task.cancel()


async def test_a_validation_that_breaks_inside_the_server_is_marked_stopped(operations, worker, ready):
    report = await operations.validate(ready, "exact_match")

    assert report["state"] == "stopped"
    assert report["stopped_because"].startswith("The validation broke inside the server")


async def test_validate_needs_an_instruction_then_challenges_then_a_review_standard(operations):
    refusal = await operations.validate(DRAFT, "exact_match")
    assert refusal.check == SERVICE_LACKS_SOMETHING
    assert "`write-instruction`" in refusal.next_step

    operations.write_instruction(DRAFT, INSTRUCTION)
    refusal = await operations.validate(DRAFT, "exact_match")
    assert refusal.check == SERVICE_LACKS_SOMETHING
    assert "`import-challenges`" in refusal.next_step

    operations.import_challenges(DRAFT, rows(1))
    refusal = await operations.validate(DRAFT, "review")
    assert refusal.check == SERVICE_LACKS_SOMETHING
    assert "`write-review-standard`" in refusal.next_step


@pytest.mark.parametrize("name, check", [(RELEASED, STATUS_DOES_NOT_ALLOW), (RETIRED, STATUS_DOES_NOT_ALLOW), (NOBODY, NO_SUCH_SERVICE)])
async def test_only_a_draft_is_validated(operations, name, check):
    assert (await operations.validate(name, "exact_match")).check == check


@pytest.mark.parametrize("name", [DRAFT, RELEASED, RETIRED])
def test_a_service_that_was_never_validated_says_so_in_every_status(operations, name):
    assert operations.read_validation_report(name) == {"name": name, "state": "no_validation_report"}


def test_the_fields_that_differ_are_named_in_the_order_of_the_expected_output():
    expected = {"category": "billing", "priority": "medium", "needs_human": False}
    assert fields_that_differ({"category": "billing", "priority": "high", "needs_human": True}, expected) == [
        "priority",
        "needs_human",
    ]
    assert fields_that_differ({"category": "billing", "priority": "medium"}, expected) == ["needs_human"]
    assert fields_that_differ({**expected, "extra": 1}, expected) == ["extra"]
    assert fields_that_differ(expected, expected) == []
