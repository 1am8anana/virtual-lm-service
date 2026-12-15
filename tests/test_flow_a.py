import asyncio
import csv
from pathlib import Path

import pytest

from service_builder.refusal import STATUS_DOES_NOT_ALLOW
from tests.stand_ins import answered, diagnosed, wrote

pytestmark = pytest.mark.anyio

NAME = "ticket-triage@helpdesk.4.0"
REQUEST = {
    "type": "object",
    "properties": {
        "subject": {"type": "string", "description": "The ticket's subject line"},
        "body": {"type": "string", "description": "The full text of the ticket"},
    },
    "required": ["subject", "body"],
    "additionalProperties": False,
}
RESPONSE = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["billing", "technical", "account", "other"]},
        "priority": {"type": "string", "enum": ["low", "medium", "high"]},
        "needs_human": {"type": "boolean"},
    },
    "required": ["category", "priority", "needs_human"],
    "additionalProperties": False,
}
EXPECTED = [
    {"category": "billing", "priority": "medium", "needs_human": False},
    {"category": "account", "priority": "high", "needs_human": False},
    {"category": "technical", "priority": "medium", "needs_human": False},
    {"category": "other", "priority": "low", "needs_human": False},
    {"category": "account", "priority": "high", "needs_human": True},
]
WRONG = {"category": "other", "priority": "low", "needs_human": True}


def worker_answers(worker, passes: list[bool]) -> None:
    for expected, passed in zip(EXPECTED, passes):
        worker.will_reply(answered(expected if passed else WRONG))


def a_round(worker, claude, instruction: str, passes: list[bool]) -> None:
    claude.will_reply(wrote("instruction", instruction))
    worker_answers(worker, passes)
    claude.will_reply(diagnosed())


def rows_of_the_sample_file() -> list[dict]:
    path = Path(__file__).parent.parent / "virtual-api-service-build-kit" / "sample-data" / "challenges.csv"
    if not path.exists():
        pytest.skip("the kit is not unzipped")
    rows = []
    for line in csv.DictReader(path.open()):
        rows.append(
            {
                "input": {"subject": line["subject"], "body": line["body"]},
                "expected_output": {
                    "category": line["expected_category"],
                    "priority": line["expected_priority"],
                    "needs_human": line["expected_needs_human"] == "true",
                },
            }
        )
    return rows


async def test_flow_a_from_an_idea_to_a_released_service(operations, worker, claude, store):
    proposed = operations.write_spec(NAME, "Classifies a helpdesk ticket.", REQUEST, RESPONSE)
    assert proposed["saved_spec"] is None
    assert store.read_service(NAME) is None

    saved = operations.save_schema(proposed["proposal"]["id"], REQUEST, RESPONSE, False, "Ploy")
    assert saved == {
        "name": NAME,
        "status": "drafted",
        "request_fields": 2,
        "response_fields": 3,
        "challenges_cleared": False,
    }

    written = operations.write_instruction(NAME, "Classify the support ticket.")
    assert written["instruction_written_by"] == "user"

    imported = operations.import_challenges(NAME, rows_of_the_sample_file())
    assert imported["imported"] == 5
    assert [row["expected_output"] for row in imported["first_rows"]] == EXPECTED

    worker_answers(worker, [False, False, True, True, False])
    report = await operations.validate(NAME, "exact_match")
    assert (report["digest"]["passed"], report["digest"]["total"]) == (2, 5)

    worker_answers(worker, [False, False, True, True, False])
    a_round(worker, claude, "Round 1.", [True, False, True, True, False])
    a_round(worker, claude, "Round 2.", [True, True, True, True, False])
    a_round(worker, claude, "Round 3.", [True, True, True, True, True])
    started = operations.steering(NAME, "exact_match", 3, None)
    assert started["state"] == "waiting"
    await asyncio.gather(*operations.steering_engine.going.values())

    run = operations.read_steering_report(NAME, None)
    assert run["ending"] == "all_passed"
    assert run["baseline"] == {"passed": 2, "total": 5}
    assert [one["passed"] for one in run["rounds"]] == [3, 4, 5]
    assert run["kept_round"] == 3
    assert operations.read_instruction(NAME) == {
        "name": NAME,
        "instruction": "Round 3.",
        "instruction_written_by": "steering",
    }

    round_2 = operations.read_steering_report(NAME, 2)
    assert round_2["instruction"] == "Round 2."
    assert round_2["digest"]["failed_challenges"][0]["number"] == 5
    assert round_2["diagnosis"]["planned_change"] == "Add the missing rule."

    spec = operations.read_spec(NAME)
    assert spec["status"] == "drafted"
    assert spec["response_schema"] == RESPONSE

    worker.will_reply(answered(EXPECTED[0]))
    used = await operations.call_service(NAME, {"subject": "Charged twice this month", "body": "I was billed twice."})
    assert used == {"service": NAME, "status": "drafted", "response": EXPECTED[0]}

    assert operations.release(NAME) == {"name": NAME, "status": "released"}
    assert operations.write_instruction(NAME, "Another.").check == STATUS_DOES_NOT_ALLOW
    worker.will_reply(answered(EXPECTED[0]))
    assert (await operations.call_service(NAME, {"subject": "a", "body": "b"}))["status"] == "released"
    assert operations.retire(NAME) == {"name": NAME, "status": "retired"}
