import pytest

from service_builder.call_checks import CallChecks
from service_builder.operations import Operations
from service_builder.refusal import (
    CALL_CARRIES_SOMETHING_UNACCEPTABLE,
    NO_SUCH_SERVICE,
    RUN_IS_GOING,
    STATUS_DOES_NOT_ALLOW,
)
from service_builder.run_a_service import RunAService
from tests.conftest import DRAFT, NOBODY, RELEASED, RETIRED, start_steering_run, start_validation_report

TRIAGE = "ticket-triage@helpdesk.3.0"


def summary_row(number: int) -> dict:
    return {
        "input": {"subject": f"Subject {number}", "body": f"Body {number}"},
        "expected_output": {"summary": f"Summary {number}"},
    }


def summary_rows(count: int) -> list[dict]:
    return [summary_row(number) for number in range(1, count + 1)]


def count(store, table: str) -> int:
    return store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_flow_a3_the_rows_are_stored_and_numbered_from_1_in_the_order_sent(operations):
    outcome = operations.import_challenges(DRAFT, summary_rows(3))

    assert outcome["imported"] == 3
    assert [row["number"] for row in outcome["first_rows"]] == [1, 2, 3]
    assert outcome["first_rows"][0] == {
        "number": 1,
        "input": {"subject": "Subject 1", "body": "Body 1"},
        "expected_output": {"summary": "Summary 1"},
    }
    assert operations.read_challenges(DRAFT)["challenges"] == outcome["first_rows"]


def test_the_answer_shows_the_first_five_rows_and_read_challenges_gives_all(operations):
    outcome = operations.import_challenges(DRAFT, summary_rows(12))

    assert outcome["imported"] == 12
    assert [row["number"] for row in outcome["first_rows"]] == [1, 2, 3, 4, 5]
    assert len(operations.read_challenges(DRAFT)["challenges"]) == 12


def test_a_first_import_says_that_nothing_was_removed(operations):
    outcome = operations.import_challenges(DRAFT, summary_rows(2))

    assert outcome["replaced"] == 0
    assert outcome["validation_report_removed"] is False
    assert outcome["steering_run_removed"] is False


def test_a_second_import_replaces_the_challenges_and_removes_both_reports(operations, store):
    operations.import_challenges(DRAFT, summary_rows(4))
    start_validation_report(store, DRAFT, "finished")
    start_steering_run(store, DRAFT, "ended")
    with store.db:
        store.db.execute(
            "INSERT INTO result (validation_id, challenge_id, passed, why, fields_that_differ) "
            "SELECT validation.id, challenge.id, 1, 'exact_match', '[]' FROM validation, challenge"
        )

    outcome = operations.import_challenges(DRAFT, summary_rows(2))

    assert outcome["imported"] == 2
    assert outcome["replaced"] == 4
    assert outcome["validation_report_removed"] is True
    assert outcome["steering_run_removed"] is True
    assert count(store, "challenge") == 2
    assert count(store, "validation") == 0
    assert count(store, "steering_run") == 0
    assert count(store, "result") == 0


def test_the_instruction_and_the_review_standard_stay(operations, store):
    operations.write_instruction(DRAFT, "Summarize the ticket.")
    operations.import_challenges(DRAFT, summary_rows(2))

    assert store.read_service(DRAFT)["instruction"] == "Summarize the ticket."


def test_one_row_that_does_not_fit_refuses_the_whole_import_and_every_such_row_is_listed(operations):
    rows = summary_rows(5)
    del rows[1]["input"]["body"]
    del rows[3]["input"]["body"]
    rows[3]["expected_output"]["summary"] = 7

    refusal = operations.import_challenges(DRAFT, rows)

    assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert refusal.what == f"2 of the 5 rows do not fit the request and the response of `{DRAFT}`."
    assert refusal.why == (
        "Row 2: `input.body` is missing. "
        "Row 4: `input.body` is missing; `expected_output.summary` must be text."
    )
    assert "Nothing was imported." in refusal.next_step
    assert operations.read_challenges(DRAFT)["challenges"] == []


def test_a_refused_import_leaves_the_earlier_challenges_and_reports(operations, store):
    operations.import_challenges(DRAFT, summary_rows(3))
    start_validation_report(store, DRAFT, "finished")

    refusal = operations.import_challenges(DRAFT, [{"input": {"subject": "No body"}, "expected_output": {}}])

    assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert count(store, "challenge") == 3
    assert count(store, "validation") == 1


def test_the_server_converts_no_values(operations):
    row = {
        "input": {"subject": "Charged twice", "body": "I was billed twice."},
        "expected_output": {"category": "billing", "priority": "medium", "needs_human": "false"},
    }

    refusal = operations.import_challenges(TRIAGE, [row])

    assert refusal.why == "Row 1: `expected_output.needs_human` must be true or false."


def test_a_row_needs_an_input_and_an_expected_output_and_nothing_else(operations):
    rows = [
        {"input": {"subject": "a", "body": "b"}},
        {"input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "s"}, "note": "extra"},
    ]

    refusal = operations.import_challenges(DRAFT, rows)

    assert refusal.why == "Row 1: `expected_output` is missing. Row 2: `note` is not one of the fields."


def test_an_import_with_no_rows_is_refused(operations):
    refusal = operations.import_challenges(DRAFT, [])
    assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert refusal.what == "The import has no rows."


def test_a_hundred_rows_are_taken_and_a_hundred_and_one_are_refused(operations):
    assert operations.import_challenges(DRAFT, summary_rows(100))["imported"] == 100

    refusal = operations.import_challenges(DRAFT, summary_rows(101))

    assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert refusal.why == "A service holds at most 100 challenges."
    assert len(operations.read_challenges(DRAFT)["challenges"]) == 100


def test_the_limit_is_a_setting(store, worker):
    operations = Operations(store, CallChecks(store, most_challenges=3), RunAService(worker))

    assert operations.import_challenges(DRAFT, summary_rows(3))["imported"] == 3
    assert operations.import_challenges(DRAFT, summary_rows(4)).why == "A service holds at most 3 challenges."


@pytest.mark.parametrize("name", [RELEASED, RETIRED])
def test_only_a_draft_takes_challenges(operations, name):
    assert operations.import_challenges(name, summary_rows(1)).check == STATUS_DOES_NOT_ALLOW


def test_a_service_that_was_never_saved_takes_no_challenges(operations):
    refusal = operations.import_challenges(NOBODY, summary_rows(1))
    assert refusal.check == NO_SUCH_SERVICE
    assert "Save schema" in refusal.next_step


def test_no_import_while_a_run_is_going(operations, store):
    start_steering_run(store, DRAFT, "running")
    assert operations.import_challenges(DRAFT, summary_rows(1)).check == RUN_IS_GOING


def test_the_status_and_the_run_are_checked_before_the_rows(operations, store):
    assert operations.import_challenges(RELEASED, []).check == STATUS_DOES_NOT_ALLOW
    start_steering_run(store, DRAFT, "running")
    assert operations.import_challenges(DRAFT, []).check == RUN_IS_GOING


@pytest.mark.parametrize("name", [DRAFT, RELEASED, RETIRED])
def test_the_challenges_are_read_in_every_status(operations, name):
    assert operations.read_challenges(name) == {"name": name, "challenges": []}


def test_deleting_a_draft_removes_its_challenges(operations, store):
    operations.import_challenges(DRAFT, summary_rows(3))
    operations.delete(DRAFT)
    assert count(store, "challenge") == 0


def test_values_arrive_unchanged(operations):
    row = {
        "input": {"subject": "ใบแจ้งหนี้ซ้ำ  ", "body": "Line one\nLine two"},
        "expected_output": {"summary": "ลูกค้าถูกเรียกเก็บเงินซ้ำ"},
    }

    operations.import_challenges(DRAFT, [row])

    stored = operations.read_challenges(DRAFT)["challenges"][0]
    assert stored["input"] == row["input"]
    assert stored["expected_output"] == row["expected_output"]
