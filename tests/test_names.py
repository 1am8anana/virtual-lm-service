import json
from pathlib import Path

import pytest

from service_builder import names

CASES = json.loads((Path(__file__).parent / "service-name.json").read_text())


def test_the_pattern_is_the_one_of_the_requirements():
    assert names.NAME.pattern == CASES["pattern"]


@pytest.mark.parametrize("name", CASES["valid"])
def test_a_valid_name_fits(name):
    assert names.fits(name)
    assert names.what_is_wrong(name) is None


@pytest.mark.parametrize("name", CASES["invalid"])
def test_an_invalid_name_is_refused_with_a_reason(name):
    assert not names.fits(name)
    assert names.what_is_wrong(name)


@pytest.mark.parametrize(
    "name, wrong_part",
    [
        ("ticket-triage@helpdesk.v3", "The version, `v3`"),
        ("ticket-triage@helpdesk.1.10", "The version, `1.10`"),
        ("ticket-triage@helpdesk.0.11", "The version, `0.11`"),
        ("ticket-triage@helpdesk.1", "The version, `1`"),
        ("ticket-triage@helpdesk.01.0", "The version, `01.0`"),
        ("ticket-triage@helpdesk", "The version is missing"),
        ("Ticket-Triage@helpdesk.1.0", "The task, `Ticket-Triage`"),
        ("ticket_triage@helpdesk.1.0", "The task, `ticket_triage`"),
        ("ticket triage@helpdesk.1.0", "The task, `ticket triage`"),
        ("ticket-triage@help.desk.1.0", "The project, `help.desk`"),
        ("ticket-triage.1.0", "exactly one @"),
        ("a@b@c.1.0", "exactly one @"),
    ],
)
def test_the_reason_says_which_part_is_wrong(name, wrong_part):
    assert wrong_part in names.what_is_wrong(name)


@pytest.mark.parametrize(
    "name, taken, suggested",
    [
        ("ticket-triage@helpdesk.2.0", {"ticket-triage@helpdesk.2.0", "ticket-triage@helpdesk.3.0"}, "ticket-triage@helpdesk.4.0"),
        ("invoice-extract@finance.1.0", {"invoice-extract@finance.1.0"}, "invoice-extract@finance.2.0"),
        ("a@b.12.3", set(), "a@b.13.0"),
    ],
)
def test_the_next_free_version_is_the_next_whole_number_that_no_service_has(name, taken, suggested):
    assert names.next_free_version(name, taken) == suggested
    assert names.fits(suggested)
