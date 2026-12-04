import pytest

from service_builder.call_checks import CallChecks
from service_builder.operations import Operations
from service_builder.server import build_operations as build_the_real_operations
from service_builder.settings import Settings
from service_builder.store import Store
from tests.load_sample_services import load_sample_services
from tests.stand_ins import StandInClaude, StandInWorker

DRAFT = "ticket-summary@helpdesk.1.0"
RELEASED = "ticket-triage@helpdesk.2.0"
RETIRED = "ticket-triage@helpdesk.1.0"
NOBODY = "nobody-home@helpdesk.1.0"

TICKET = {"subject": "Charged twice this month", "body": "I was billed twice for my November subscription."}
SUMMARY = {"summary": "The customer was charged twice in November."}
A_SPEC = {
    "request_schema": {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
        "additionalProperties": False,
    },
    "response_schema": {
        "type": "object",
        "properties": {"label": {"type": "string"}},
        "required": ["label"],
        "additionalProperties": False,
    },
}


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
def claude() -> StandInClaude:
    return StandInClaude()


@pytest.fixture
def operations(store: Store, worker: StandInWorker, claude: StandInClaude) -> Operations:
    return build_operations(store, worker, claude)


def build_operations(store, worker, claude, **changed_settings) -> Operations:
    settings = Settings(**{"validate_wait_seconds": 5.0, **changed_settings})
    return build_the_real_operations(settings, store, worker, claude)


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
