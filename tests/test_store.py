import sqlite3

import pytest

from service_builder import store as the_store
from service_builder.store import Store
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


def a_database_from_before_a_run_could_be_stopped(folder) -> str:
    now = the_store.SCHEMA.read_text()
    before = now.replace("'no_improvement', 'stopped', 'failed'", "'no_improvement', 'failed'")
    assert before != now
    database = str(folder / "before.db")
    old = sqlite3.connect(database)
    old.executescript(before)
    old.execute(
        "INSERT INTO service (name, description, status, request_schema, response_schema, instruction, "
        "instruction_written_by, created_by, created_at) "
        "VALUES ('task@project.1.0', 'A task', 'drafted', '{}', '{}', 'Start.', 'user', 'someone', '2026-12-01')"
    )
    old.execute(
        "INSERT INTO steering_run (id, service_name, state, ending, failed_because, pass_criteria, round_limit, "
        "starting_instruction, starting_written_by, kept_round, started_at) "
        "VALUES (15, 'task@project.1.0', 'ended', 'failed', 'It broke.', 'review', 15, 'Start.', 'user', NULL, '2026-12-15')"
    )
    old.execute("INSERT INTO round (id, run_id, number, instruction, step) VALUES (40, 15, 1, 'Round 1.', 5)")
    old.execute(
        "INSERT INTO validation (id, baseline_of_run, state, pass_criteria, instruction_tested, started_at, digest) "
        "VALUES (70, 15, 'finished', 'review', 'Start.', '2026-12-15', '{\"passed\": 1}')"
    )
    old.execute(
        "INSERT INTO validation (id, validation_of_round, state, pass_criteria, instruction_tested, started_at, digest) "
        "VALUES (71, 40, 'finished', 'review', 'Round 1.', '2026-12-15', '{\"passed\": 2}')"
    )
    old.commit()
    old.close()
    return database


def test_a_database_from_before_a_run_could_be_stopped_is_changed_once_and_keeps_all_it_holds(tmp_path):
    database = a_database_from_before_a_run_could_be_stopped(tmp_path)

    store = Store(database)

    run = store.read_run(15)
    assert (run["service_name"], run["ending"], run["failed_because"], run["round_limit"]) == (
        "task@project.1.0",
        "failed",
        "It broke.",
        15,
    )
    assert [(one["id"], one["number"], one["instruction"]) for one in store.read_rounds(15)] == [(40, 1, "Round 1.")]
    assert count(store, "validation") == 2
    assert store.db.execute("PRAGMA foreign_key_check").fetchall() == []
    assert store.db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    names = {row["name"] for row in store.db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert "steering_run_that_may_stop" not in names

    with store.db:
        store.db.execute("UPDATE steering_run SET ending = 'stopped' WHERE id = 15")
    assert Store(database).read_run(15)["ending"] == "stopped"


def test_after_the_change_a_new_run_does_not_take_the_number_of_an_earlier_one(tmp_path):
    database = a_database_from_before_a_run_could_be_stopped(tmp_path)
    store = Store(database)
    with store.db:
        store.db.execute("DELETE FROM steering_run WHERE id = 15")

    run_id = store.open_steering_run(
        name="task@project.1.0",
        pass_criteria="exact_match",
        round_limit=3,
        knowledge=None,
        starting_instruction="Start.",
        starting_written_by="user",
    )

    assert run_id == 16
    assert count(store, "round") == 0
    assert count(store, "validation") == 0
