import pytest

from service_builder.call_checks import READS
from service_builder.refusal import (
    NAME_DOES_NOT_FIT,
    NO_SUCH_SERVICE,
    RUN_IS_GOING,
    STATUS_DOES_NOT_ALLOW,
)
from tests.conftest import DRAFT, NOBODY, RELEASED, RETIRED, start_steering_run, start_validation_report

EVERY_STATUS = [DRAFT, RELEASED, RETIRED]


@pytest.mark.parametrize("call", sorted(READS) + ["release", "retire", "delete", "call-service"])
def test_a_call_on_a_name_that_does_not_exist_is_refused(checks, call):
    refusal = checks.check(call, NOBODY)
    assert refusal.check == NO_SUCH_SERVICE


def test_write_spec_for_a_new_name_goes_ahead_when_the_name_fits(checks):
    assert checks.check("write-spec", NOBODY) is None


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
        ("call-service", DRAFT, True),
        ("call-service", RELEASED, True),
        ("call-service", RETIRED, False),
        ("write-spec", DRAFT, True),
        ("write-spec", RELEASED, False),
        ("write-instruction", RETIRED, False),
        ("validate", RELEASED, False),
        ("steering", RETIRED, False),
    ],
)
def test_the_status_decides_which_call_is_allowed(checks, call, name, allowed):
    refusal = checks.check(call, name)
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


@pytest.mark.parametrize("call", sorted(READS) + ["call-service"])
def test_while_a_run_is_going_reads_and_use_go_ahead(checks, store, call):
    start_steering_run(store, DRAFT)
    assert checks.check(call, DRAFT) is None


def test_the_status_is_checked_before_the_run(checks, store):
    start_steering_run(store, DRAFT)
    assert checks.check("retire", DRAFT).check == STATUS_DOES_NOT_ALLOW


def test_a_refusal_has_three_parts_and_says_which_check_failed(checks):
    refusal = checks.check("delete", RELEASED)
    assert set(refusal.as_data()) == {"refused", "check", "what", "why", "next_step"}
    assert refusal.as_text() == f"{refusal.what} {refusal.why} {refusal.next_step}"
