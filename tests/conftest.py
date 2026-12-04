import pytest

from service_builder.call_checks import CallChecks
from service_builder.operations import Operations
from service_builder.run_a_service import RunAService
from service_builder.store import Store
from service_builder.validation import Validation
from tests.load_sample_services import load_sample_services
from tests.stand_ins import StandInWorker

DRAFT = "ticket-summary@helpdesk.1.0"
RELEASED = "ticket-triage@helpdesk.2.0"
RETIRED = "ticket-triage@helpdesk.1.0"
NOBODY = "nobody-home@helpdesk.1.0"

TICKET = {"subject": "Charged twice this month", "body": "I was billed twice for my November subscription."}
SUMMARY = {"summary": "The customer was charged twice in November."}


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def store() -> Store:
    store = Store(":memory:")
    load_sample_services(store)
    return store


@pytest.fixture
def checks(store: Store) -> CallChecks:
    return CallChecks(store)


@pytest.fixture
def worker() -> StandInWorker:
    return StandInWorker()


@pytest.fixture
def operations(store: Store, checks: CallChecks, worker: StandInWorker) -> Operations:
    return build_operations(store, checks, worker)


def build_operations(store, checks, worker, validate_wait_seconds: float = 5.0) -> Operations:
    run_a_service = RunAService(worker)
    return Operations(
        store=store,
        checks=checks,
        run_a_service=run_a_service,
        validation=Validation(store, run_a_service),
        validate_wait_seconds=validate_wait_seconds,
    )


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
