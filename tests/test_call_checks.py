import pytest

from service_builder.call_checks import READS
from service_builder.refusal import (
    CALL_CARRIES_SOMETHING_UNACCEPTABLE,
    NAME_DOES_NOT_FIT,
    NO_SUCH_SERVICE,
    RUN_IS_GOING,
    SERVICE_LACKS_SOMETHING,
    STATUS_DOES_NOT_ALLOW,
)
from tests.conftest import (
    A_SPEC,
    DRAFT,
    NOBODY,
    RELEASED,
    RETIRED,
    TICKET,
    start_steering_run,
    start_validation_report,
)

EVERY_STATUS = [DRAFT, RELEASED, RETIRED]


@pytest.mark.parametrize("call", sorted(READS) + ["release", "retire", "delete", "call-service"])
def test_a_call_on_a_name_that_does_not_exist_is_refused(checks, call):
    refusal = checks.check(call, NOBODY)
    assert refusal.check == NO_SUCH_SERVICE


def test_write_spec_for_a_new_name_goes_ahead_when_the_name_fits(checks):
    assert checks.check("write-spec", NOBODY, carried=A_SPEC) is None


def test_write_spec_for_a_new_name_is_refused_when_the_name_does_not_fit(checks):
    refusal = checks.check("write-spec", "ticket-triage@helpdesk.v3")
    assert refusal.check == NAME_DOES_NOT_FIT
    assert "The version, `v3`" in refusal.why


@pytest.mark.parametrize("call", sorted(READS))
@pytest.mark.parametrize("name", EVERY_STATUS)
def test_a_read_goes_ahead_in_every_status(checks, call, name):
    assert checks.check(call, name) is None


@pytest.mark.parametrize(
    "call, name, allowed",
    [
        ("release", DRAFT, True),
        ("release", RELEASED, False),
        ("release", RETIRED, False),
        ("retire", DRAFT, False),
        ("retire", RELEASED, True),
        ("retire", RETIRED, False),
        ("delete", DRAFT, True),
        ("delete", RELEASED, False),
        ("delete", RETIRED, False),
        ("write-spec", DRAFT, True),
        ("write-spec", RELEASED, False),
        ("write-instruction", RETIRED, False),
        ("validate", RELEASED, False),
        ("steering", RETIRED, False),
    ],
)
def test_the_status_decides_which_call_is_allowed(checks, call, name, allowed):
    refusal = checks.check(call, name, carried=A_SPEC)
    if allowed:
        assert refusal is None
    else:
        assert refusal.check == STATUS_DOES_NOT_ALLOW


def test_retiring_a_draft_names_the_next_step(checks):
    refusal = checks.check("retire", DRAFT)
    assert refusal.what == f"`{DRAFT}` is a draft."
    assert refusal.why == "Only a released service can be retired."
    assert refusal.next_step == "Release it first, or delete it."


@pytest.mark.parametrize("call", ["release", "delete", "write-spec", "write-instruction", "validate", "steering"])
def test_while_a_run_is_going_every_change_is_refused(checks, store, call):
    start_steering_run(store, DRAFT)
    assert checks.check(call, DRAFT).check == RUN_IS_GOING


def test_a_running_validation_counts_as_a_run(checks, store):
    start_validation_report(store, DRAFT)
    assert checks.check("delete", DRAFT).check == RUN_IS_GOING


@pytest.mark.parametrize("call", sorted(READS))
def test_while_a_run_is_going_reads_go_ahead(checks, store, call):
    start_steering_run(store, DRAFT)
    assert checks.check(call, DRAFT) is None


def test_while_a_run_is_going_a_use_goes_ahead(checks, store):
    store.write_instruction(DRAFT, "Summarize the ticket.", "user")
    start_steering_run(store, DRAFT)
    assert checks.check("call-service", DRAFT, carried=TICKET) is None


@pytest.mark.parametrize("name", [DRAFT, RELEASED])
def test_a_drafted_and_a_released_service_can_be_used(checks, store, name):
    store.write_instruction(name, "Summarize the ticket.", "user")
    assert checks.check("call-service", name, carried=TICKET) is None


def test_a_retired_service_cannot_be_used(checks, store):
    store.write_instruction(RETIRED, "Classify the ticket.", "user")
    refusal = checks.check("call-service", RETIRED, carried=TICKET)
    assert refusal.check == STATUS_DOES_NOT_ALLOW
    assert refusal.why == "A retired service can no longer be used."


def test_a_service_with_no_instruction_cannot_be_used_and_the_tool_that_adds_it_is_named(checks):
    refusal = checks.check("call-service", DRAFT, carried=TICKET)
    assert refusal.check == SERVICE_LACKS_SOMETHING
    assert "`write-instruction`" in refusal.next_step


def test_a_released_service_with_no_instruction_can_only_be_retired(checks):
    refusal = checks.check("call-service", RELEASED, carried=TICKET)
    assert refusal.check == SERVICE_LACKS_SOMETHING
    assert refusal.next_step == "Retire it, and create a new version that has an instruction."


def test_a_request_that_does_not_fit_names_the_fields(checks, store):
    store.write_instruction(DRAFT, "Summarize the ticket.", "user")
    refusal = checks.check("call-service", DRAFT, carried={"subject": "Charged twice", "colour": "red"})
    assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert refusal.why == "`body` is missing; `colour` is not one of the fields."


def test_what_the_service_has_is_checked_before_what_the_call_carries(checks):
    refusal = checks.check("call-service", DRAFT, carried={"nothing": "fits"})
    assert refusal.check == SERVICE_LACKS_SOMETHING


def test_the_status_is_checked_before_the_run(checks, store):
    start_steering_run(store, DRAFT)
    assert checks.check("retire", DRAFT).check == STATUS_DOES_NOT_ALLOW


def test_a_refusal_has_three_parts_and_says_which_check_failed(checks):
    refusal = checks.check("delete", RELEASED)
    assert set(refusal.as_data()) == {"refused", "check", "what", "why", "next_step"}
    assert refusal.as_text() == f"{refusal.what} {refusal.why} {refusal.next_step}"
