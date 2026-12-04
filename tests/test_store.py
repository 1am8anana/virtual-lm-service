import sqlite3

import pytest

from tests.conftest import DRAFT, start_steering_run, start_validation_report

SEVEN_TABLES = {"service", "proposal", "challenge", "validation", "result", "steering_run", "round"}


def count(store, table: str) -> int:
    return store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def add_proposal(store, name: str, state: str) -> None:
    with store.db:
        store.db.execute(
            "INSERT INTO proposal (service_name, description, request_schema, response_schema, state) "
            "VALUES (?, 'A description', '{}', '{}', ?)",
            (name, state),
        )


def test_the_store_has_the_seven_tables(store):
    rows = store.db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    assert {row["name"] for row in rows} == SEVEN_TABLES


def test_a_service_is_read_with_its_schemas_as_json(store):
    service = store.read_service(DRAFT)
    assert service["status"] == "drafted"
    assert service["created_by"] == "Ploy"
    assert service["request_schema"]["properties"]["subject"]["type"] == "string"
    assert service["instruction"] is None


def test_a_service_that_does_not_exist_reads_as_none(store):
    assert store.read_service("nobody-home@helpdesk.1.0") is None


def test_the_list_has_name_status_and_description_only(store):
    services = store.list_services()
    assert len(services) == 6
    assert set(services[0]) == {"name", "status", "description"}


def test_a_name_is_unique(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.create_service(DRAFT, "Again", {}, {}, "Ploy")


def test_deleting_removes_what_hangs_on_the_service_and_leaves_its_proposals(store):
    with store.db:
        store.db.execute(
            "INSERT INTO challenge (service_name, number, input, expected_output) VALUES (?, 1, '{}', '{}')",
            (DRAFT,),
        )
    start_validation_report(store, DRAFT, "finished")
    start_steering_run(store, DRAFT, "ended")
    add_proposal(store, DRAFT, "saved")

    store.delete_service(DRAFT)

    assert store.read_service(DRAFT) is None
    assert count(store, "challenge") == 0
    assert count(store, "validation") == 0
    assert count(store, "steering_run") == 0
    assert count(store, "proposal") == 1


def test_one_open_proposal_for_each_name(store):
    add_proposal(store, DRAFT, "open")
    add_proposal(store, DRAFT, "replaced")
    with pytest.raises(sqlite3.IntegrityError):
        add_proposal(store, DRAFT, "open")


def test_a_validation_has_exactly_one_owner(store):
    with pytest.raises(sqlite3.IntegrityError):
        with store.db:
            store.db.execute(
                "INSERT INTO validation (state, pass_criteria, instruction_tested, started_at) "
                "VALUES ('running', 'exact_match', 'Classify.', '2026-12-04T00:00:00+00:00')"
            )


def test_a_round_is_added_before_its_instruction_is_written(store):
    start_steering_run(store, DRAFT, "running")
    with store.db:
        store.db.execute("INSERT INTO round (run_id, number, step) VALUES (1, 1, 1)")
    round_row = store.db.execute("SELECT instruction, step FROM round").fetchone()
    assert round_row["instruction"] is None
    assert round_row["step"] == 1


def test_no_run_is_going_on_a_fresh_service(store):
    assert not store.run_going(DRAFT)


@pytest.mark.parametrize("state, going", [("waiting", True), ("running", True), ("ended", False)])
def test_a_steering_run_is_going_until_it_has_ended(store, state, going):
    start_steering_run(store, DRAFT, state)
    assert store.run_going(DRAFT) is going


@pytest.mark.parametrize("state, going", [("running", True), ("finished", False), ("stopped", False)])
def test_a_validation_report_is_going_while_it_is_running(store, state, going):
    start_validation_report(store, DRAFT, state)
    assert store.run_going(DRAFT) is going
