import pytest

from service_builder.refusal import (
    CALL_CARRIES_SOMETHING_UNACCEPTABLE,
    NAME_DOES_NOT_FIT,
    NO_SUCH_SERVICE,
    RUN_IS_GOING,
    SERVICE_LACKS_SOMETHING,
    STATUS_DOES_NOT_ALLOW,
    Refusal,
)
from tests.conftest import A_SPEC, DRAFT, RELEASED, RETIRED, TICKET, start_steering_run, start_validation_report

pytestmark = pytest.mark.anyio

SIX_CHECKS = {
    NO_SUCH_SERVICE,
    NAME_DOES_NOT_FIT,
    STATUS_DOES_NOT_ALLOW,
    RUN_IS_GOING,
    SERVICE_LACKS_SOMETHING,
    CALL_CARRIES_SOMETHING_UNACCEPTABLE,
}
ROW = {"input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "c"}}
REQUEST = A_SPEC["request_schema"]
RESPONSE = A_SPEC["response_schema"]


def is_a_refusal(outcome, check: str) -> Refusal:
    assert isinstance(outcome, Refusal)
    assert outcome.check == check
    assert outcome.check in SIX_CHECKS
    for part in (outcome.what, outcome.why, outcome.next_step):
        assert part.strip() != ""
        assert part.endswith(".")
    assert outcome.as_text() == f"{outcome.what} {outcome.why} {outcome.next_step}"
    return outcome


def snapshot(store) -> list[str]:
    return list(store.db.iterdump())


def test_steering_with_no_challenges(operations):
    refusal = is_a_refusal(operations.steering(DRAFT, "exact_match", 3, None), SERVICE_LACKS_SOMETHING)
    assert refusal.what == f"`{DRAFT}` has no challenges yet."
    assert "`import-challenges`" in refusal.next_step
    assert "attach a file with them, or paste them into the chat" in refusal.next_step


@pytest.mark.parametrize("going", ["steering run", "validation"])
async def test_steering_or_validate_while_a_run_is_going(operations, store, going):
    operations.write_instruction(DRAFT, "Summarize.")
    operations.import_challenges(DRAFT, [ROW])
    if going == "steering run":
        start_steering_run(store, DRAFT, "running")
    else:
        start_validation_report(store, DRAFT, "running")

    for outcome in [operations.steering(DRAFT, "exact_match", 3, None), await operations.validate(DRAFT, "exact_match")]:
        refusal = is_a_refusal(outcome, RUN_IS_GOING)
        assert refusal.next_step == "Wait until the run has finished, then try again."


async def test_validate_with_review_and_no_review_standard(operations):
    operations.write_instruction(DRAFT, "Summarize.")
    operations.import_challenges(DRAFT, [ROW])

    refusal = is_a_refusal(await operations.validate(DRAFT, "review"), SERVICE_LACKS_SOMETHING)

    assert refusal.what == f"`{DRAFT}` has no review standard yet."
    assert "`write-review-standard`" in refusal.next_step
    assert "trainer" in refusal.next_step


async def test_the_trainer_writes_a_standard_for_a_service_with_no_challenges(operations):
    refusal = is_a_refusal(await operations.write_review_standard(DRAFT, None, None), SERVICE_LACKS_SOMETHING)
    assert refusal.why == "The trainer writes a review standard from the challenges of the service."


def test_an_import_of_more_than_100_rows(operations):
    refusal = is_a_refusal(operations.import_challenges(DRAFT, [ROW] * 101), CALL_CARRIES_SOMETHING_UNACCEPTABLE)
    assert refusal.why == "A service holds at most 100 challenges."


def test_an_import_of_no_rows(operations):
    refusal = is_a_refusal(operations.import_challenges(DRAFT, []), CALL_CARRIES_SOMETHING_UNACCEPTABLE)
    assert refusal.what == "The import has no rows."
    assert "at least one row" in refusal.next_step


def test_an_import_before_the_spec_was_saved(operations):
    operations.write_spec("refund-check@finance.1.0", "Finds refunds.", REQUEST, RESPONSE)

    refusal = is_a_refusal(operations.import_challenges("refund-check@finance.1.0", [ROW]), NO_SUCH_SERVICE)

    assert "Save schema" in refusal.next_step


def test_an_import_with_rows_that_do_not_fit(operations):
    rows = [ROW, {"input": {"subject": "a"}, "expected_output": {"summary": "c"}}, ROW, {"input": {"subject": "a"}, "expected_output": {"summary": "c"}}]

    refusal = is_a_refusal(operations.import_challenges(DRAFT, rows), CALL_CARRIES_SOMETHING_UNACCEPTABLE)

    assert refusal.why == "Row 2: `input.body` is missing. Row 4: `input.body` is missing."
    assert refusal.next_step.startswith("Nothing was imported.")


def test_challenges_in_any_form_are_taken_by_claude_from_the_tools_description():
    from service_builder.tools import IMPORT_CHALLENGES

    assert "in any form" in IMPORT_CHALLENGES
    assert "rows typed or pasted into the chat" in IMPORT_CHALLENGES
    assert "Do not ask for another format." in IMPORT_CHALLENGES
    assert "must be" not in IMPORT_CHALLENGES


def test_claude_fits_a_value_only_when_its_meaning_is_clear_and_says_so():
    from service_builder.tools import IMPORT_CHALLENGES

    assert "Fit a value to the spec when its meaning is clear" in IMPORT_CHALLENGES
    assert "when fitting a value would be a guess" in IMPORT_CHALLENGES
    assert "name every value you changed in step 5" in IMPORT_CHALLENGES


def test_nothing_that_can_be_read_as_challenges_is_turned_away_by_claude_from_the_tools_description():
    from service_builder.tools import IMPORT_CHALLENGES

    assert "If you find no challenges in what the user gave, say so and do not call this tool." in IMPORT_CHALLENGES


async def test_validate_or_a_call_with_no_instruction(operations):
    operations.import_challenges(DRAFT, [ROW])

    for outcome in [await operations.validate(DRAFT, "exact_match"), await operations.call_service(DRAFT, TICKET)]:
        refusal = is_a_refusal(outcome, SERVICE_LACKS_SOMETHING)
        assert refusal.what == f"`{DRAFT}` has no instruction yet."
        assert "`write-instruction`" in refusal.next_step
        assert "`steering`" in refusal.next_step


async def test_a_change_to_a_released_service_names_a_free_new_version(operations):
    changes = [
        operations.write_spec(RELEASED, "New.", REQUEST, RESPONSE),
        operations.write_instruction(RELEASED, "Classify."),
        operations.import_challenges(RELEASED, [ROW]),
        await operations.write_review_standard(RELEASED, "A standard.", None),
    ]

    for outcome in changes:
        refusal = is_a_refusal(outcome, STATUS_DOES_NOT_ALLOW)
        assert refusal.why == "A released service is read-only."
        assert refusal.next_step == "Create a new version instead, such as `ticket-triage@helpdesk.4.0`."


async def test_every_change_while_a_run_is_going(operations, store):
    operations.write_instruction(DRAFT, "Summarize.")
    operations.import_challenges(DRAFT, [ROW])
    start_steering_run(store, DRAFT, "running")
    changes = [
        operations.write_spec(DRAFT, "New.", REQUEST, RESPONSE),
        operations.write_instruction(DRAFT, "Another."),
        operations.import_challenges(DRAFT, [ROW]),
        await operations.write_review_standard(DRAFT, "A standard.", None),
        operations.release(DRAFT),
        operations.delete(DRAFT),
    ]

    for outcome in changes:
        refusal = is_a_refusal(outcome, RUN_IS_GOING)
        assert refusal.why == "While a run is going, a service can only be read and used."
    assert operations.read_spec(DRAFT)["status"] == "drafted"


@pytest.mark.parametrize("name", [RELEASED, RETIRED])
async def test_validate_or_steer_a_service_that_is_not_a_draft(operations, name):
    validated = is_a_refusal(await operations.validate(name, "exact_match"), STATUS_DOES_NOT_ALLOW)
    steered = is_a_refusal(operations.steering(name, "exact_match", 3, None), STATUS_DOES_NOT_ALLOW)

    assert validated.why == "Only a draft can be validated."
    assert steered.why == "Only a draft can be steered."
    assert "`ticket-triage@helpdesk.4.0`" in validated.next_step


def test_retire_a_draft(operations):
    refusal = is_a_refusal(operations.retire(DRAFT), STATUS_DOES_NOT_ALLOW)
    assert refusal.as_text() == f"`{DRAFT}` is a draft. Only a released service can be retired. Release it first, or delete it."


def test_delete_a_released_or_a_retired_service(operations):
    released = is_a_refusal(operations.delete(RELEASED), STATUS_DOES_NOT_ALLOW)
    retired = is_a_refusal(operations.delete(RETIRED), STATUS_DOES_NOT_ALLOW)

    assert released.why.startswith("Only a draft can be deleted")
    assert released.next_step == "Retire it if it should no longer be used."
    assert retired.why.startswith("Only a draft can be deleted")


async def test_a_call_to_a_retired_service(operations):
    refusal = is_a_refusal(await operations.call_service(RETIRED, TICKET), STATUS_DOES_NOT_ALLOW)
    assert refusal.why == "A retired service can no longer be used."


async def test_a_call_with_a_request_that_does_not_fit(operations):
    operations.write_instruction(DRAFT, "Summarize.")

    refusal = is_a_refusal(await operations.call_service(DRAFT, {"subject": "No body"}), CALL_CARRIES_SOMETHING_UNACCEPTABLE)

    assert refusal.why == "`body` is missing."


def test_a_new_service_with_a_name_that_does_not_fit(operations):
    refusal = is_a_refusal(
        operations.write_spec("ticket-triage@helpdesk.v3", "Classifies.", REQUEST, RESPONSE),
        NAME_DOES_NOT_FIT,
    )
    assert refusal.why == (
        "The version, `v3`, does not fit. "
        "A version is a whole number, a point and exactly one digit, such as 1.0."
    )


async def test_no_refusal_changes_anything(operations, store):
    operations.write_instruction(DRAFT, "Summarize.")
    before = snapshot(store)

    operations.steering(DRAFT, "exact_match", 3, None)
    await operations.validate(DRAFT, "review")
    await operations.write_review_standard(DRAFT, None, None)
    operations.import_challenges(DRAFT, [])
    operations.import_challenges(DRAFT, [{"input": {}, "expected_output": {}}])
    operations.write_instruction(RELEASED, "Classify.")
    operations.retire(DRAFT)
    operations.delete(RELEASED)
    operations.delete(RETIRED)
    await operations.call_service(RETIRED, TICKET)
    await operations.call_service(DRAFT, {"subject": "No body"})
    operations.write_spec("ticket-triage@helpdesk.v3", "Classifies.", REQUEST, RESPONSE)

    assert snapshot(store) == before
