import pytest

from service_builder.call_checks import CallChecks
from service_builder.operations import Operations
from service_builder.store import Store
from tests.load_sample_services import load_sample_services

DRAFT = "ticket-summary@helpdesk.1.0"
RELEASED = "ticket-triage@helpdesk.2.0"
RETIRED = "ticket-triage@helpdesk.1.0"
NOBODY = "nobody-home@helpdesk.1.0"


@pytest.fixture
def store() -> Store:
    store = Store(":memory:")
    load_sample_services(store)
    return store


@pytest.fixture
def checks(store: Store) -> CallChecks:
    return CallChecks(store)


@pytest.fixture
def operations(store: Store, checks: CallChecks) -> Operations:
    return Operations(store, checks)


def start_steering_run(store: Store, name: str, state: str = "waiting") -> None:
    with store.db:
        store.db.execute(
            "INSERT INTO steering_run (service_name, state, pass_criteria, round_limit, started_at) "
            "VALUES (?, ?, 'exact_match', 3, '2026-12-04T00:00:00+00:00')",
            (name, state),
        )


def start_validation_report(store: Store, name: str, state: str = "running") -> None:
    with store.db:
        store.db.execute(
            "INSERT INTO validation (report_of_service, state, pass_criteria, instruction_tested, started_at) "
            "VALUES (?, ?, 'exact_match', 'Classify the ticket.', '2026-12-04T00:00:00+00:00')",
            (name, state),
        )
