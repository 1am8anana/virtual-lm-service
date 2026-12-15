import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = Path(__file__).parent / "schema.sql"
A_RUN_MAY_END_AS_STOPPED = Path(__file__).parent / "a_run_may_end_as_stopped.sql"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, database: Path | str):
        if str(database) != ":memory:":
            Path(database).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(database)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA.read_text())
        self.let_a_run_end_as_stopped()

    def let_a_run_end_as_stopped(self) -> None:
        made_with = self.db.execute("SELECT sql FROM sqlite_master WHERE name = 'steering_run'").fetchone()["sql"]
        if "'stopped'" not in made_with:
            self.db.executescript(A_RUN_MAY_END_AS_STOPPED.read_text())

    def list_services(self) -> list[dict]:
        rows = self.db.execute("SELECT name, status, description FROM service ORDER BY name")
        return [dict(row) for row in rows]

    def read_service(self, name: str) -> dict | None:
        row = self.db.execute("SELECT * FROM service WHERE name = ?", (name,)).fetchone()
        if row is None:
            return None
        service = dict(row)
        service["request_schema"] = json.loads(service["request_schema"])
        service["response_schema"] = json.loads(service["response_schema"])
        return service

    def create_service(
        self,
        name: str,
        description: str,
        request_schema: dict,
        response_schema: dict,
        created_by: str,
    ) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO service (name, description, status, request_schema, response_schema, created_by, created_at) "
                "VALUES (?, ?, 'drafted', ?, ?, ?, ?)",
                (name, description, json.dumps(request_schema), json.dumps(response_schema), created_by, now()),
            )

    def open_proposal(self, name: str, description: str, request_schema: dict, response_schema: dict) -> int:
        with self.db:
            self.db.execute(
                "UPDATE proposal SET state = 'replaced' WHERE service_name = ? AND state = 'open'",
                (name,),
            )
            added = self.db.execute(
                "INSERT INTO proposal (service_name, description, request_schema, response_schema, state) "
                "VALUES (?, ?, ?, ?, 'open')",
                (
                    name,
                    description,
                    json.dumps(request_schema, ensure_ascii=False),
                    json.dumps(response_schema, ensure_ascii=False),
                ),
            )
        return added.lastrowid

    def read_proposal(self, proposal_id: int) -> dict | None:
        row = self.db.execute("SELECT * FROM proposal WHERE id = ?", (proposal_id,)).fetchone()
        if row is None:
            return None
        proposal = dict(row)
        proposal["request_schema"] = json.loads(proposal["request_schema"])
        proposal["response_schema"] = json.loads(proposal["response_schema"])
        if proposal["unsaved_edits"] is not None:
            proposal["unsaved_edits"] = json.loads(proposal["unsaved_edits"])
        return proposal

    def keep_unsaved_edits(self, proposal_id: int, unsaved_edits: object) -> None:
        with self.db:
            self.db.execute(
                "UPDATE proposal SET unsaved_edits = ? WHERE id = ?",
                (json.dumps(unsaved_edits, ensure_ascii=False), proposal_id),
            )

    def save_spec(
        self,
        proposal: dict,
        request_schema: dict,
        response_schema: dict,
        created_by: str,
        clear_challenges: bool,
    ) -> None:
        name = proposal["service_name"]
        request_text = json.dumps(request_schema, ensure_ascii=False)
        response_text = json.dumps(response_schema, ensure_ascii=False)
        with self.db:
            changed = self.db.execute(
                "UPDATE service SET description = ?, request_schema = ?, response_schema = ? WHERE name = ?",
                (proposal["description"], request_text, response_text, name),
            )
            if changed.rowcount == 0:
                self.db.execute(
                    "INSERT INTO service "
                    "(name, description, status, request_schema, response_schema, created_by, created_at) "
                    "VALUES (?, ?, 'drafted', ?, ?, ?, ?)",
                    (name, proposal["description"], request_text, response_text, created_by, now()),
                )
            if clear_challenges:
                self.db.execute("DELETE FROM validation WHERE report_of_service = ?", (name,))
                self.db.execute("DELETE FROM steering_run WHERE service_name = ?", (name,))
                self.db.execute("DELETE FROM challenge WHERE service_name = ?", (name,))
            self.db.execute("UPDATE proposal SET state = 'saved' WHERE id = ?", (proposal["id"],))

    def set_status(self, name: str, status: str) -> None:
        with self.db:
            self.db.execute("UPDATE service SET status = ? WHERE name = ?", (status, name))

    def write_instruction(self, name: str, instruction: str, written_by: str) -> None:
        with self.db:
            self.db.execute(
                "UPDATE service SET instruction = ?, instruction_written_by = ? WHERE name = ?",
                (instruction, written_by, name),
            )

    def count_challenges(self, name: str) -> int:
        row = self.db.execute("SELECT COUNT(*) FROM challenge WHERE service_name = ?", (name,)).fetchone()
        return row[0]

    def read_challenges(self, name: str) -> list[dict]:
        rows = self.db.execute(
            "SELECT id, number, input, expected_output FROM challenge WHERE service_name = ? ORDER BY number",
            (name,),
        )
        return [
            {
                "id": row["id"],
                "number": row["number"],
                "input": json.loads(row["input"]),
                "expected_output": json.loads(row["expected_output"]),
            }
            for row in rows
        ]

    def replace_challenges(self, name: str, rows: list[dict]) -> dict:
        replaced = self.count_challenges(name)
        with self.db:
            report = self.db.execute("DELETE FROM validation WHERE report_of_service = ?", (name,))
            run = self.db.execute("DELETE FROM steering_run WHERE service_name = ?", (name,))
            self.db.execute("DELETE FROM challenge WHERE service_name = ?", (name,))
            for number, row in enumerate(rows, start=1):
                self.db.execute(
                    "INSERT INTO challenge (service_name, number, input, expected_output) VALUES (?, ?, ?, ?)",
                    (
                        name,
                        number,
                        json.dumps(row["input"], ensure_ascii=False),
                        json.dumps(row["expected_output"], ensure_ascii=False),
                    ),
                )
        return {
            "replaced": replaced,
            "validation_report_removed": report.rowcount > 0,
            "steering_run_removed": run.rowcount > 0,
        }

    def open_validation(
        self,
        owner: str,
        owner_key: object,
        pass_criteria: str,
        instruction_tested: str,
        review_standard_used: str | None,
    ) -> int:
        with self.db:
            self.db.execute(f"DELETE FROM validation WHERE {owner} = ?", (owner_key,))
            added = self.db.execute(
                f"INSERT INTO validation "
                f"({owner}, state, pass_criteria, instruction_tested, review_standard_used, started_at) "
                f"VALUES (?, 'running', ?, ?, ?, ?)",
                (owner_key, pass_criteria, instruction_tested, review_standard_used, now()),
            )
        return added.lastrowid

    def finish_validation(self, validation_id: int, results: list[dict], digest: dict) -> None:
        with self.db:
            for result in results:
                review = result["review"] or {}
                self.db.execute(
                    "INSERT INTO result (validation_id, challenge_id, answer, passed, why, fields_that_differ, "
                    "review_verdict, review_explanation, review_failed_fields, review_standard_gap) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        validation_id,
                        result["challenge_id"],
                        None if result["answer"] is None else json.dumps(result["answer"], ensure_ascii=False),
                        result["passed"],
                        result["why"],
                        json.dumps(result["fields_that_differ"], ensure_ascii=False),
                        review.get("verdict"),
                        review.get("explanation"),
                        None if not review else json.dumps(review["failed_fields"], ensure_ascii=False),
                        review.get("standard_gap"),
                    ),
                )
            self.db.execute(
                "UPDATE validation SET state = 'finished', digest = ? WHERE id = ?",
                (json.dumps(digest, ensure_ascii=False), validation_id),
            )

    def set_batches_total(self, validation_id: int, total: int) -> None:
        with self.db:
            self.db.execute("UPDATE validation SET batches_total = ? WHERE id = ?", (total, validation_id))

    def add_batch_done(self, validation_id: int) -> None:
        with self.db:
            self.db.execute("UPDATE validation SET batches_done = batches_done + 1 WHERE id = ?", (validation_id,))

    def stop_validation(self, validation_id: int, because: str) -> None:
        with self.db:
            self.db.execute(
                "UPDATE validation SET state = 'stopped', stopped_because = ? WHERE id = ?",
                (because, validation_id),
            )

    def stop_validations_of_run(self, run_id: int, because: str) -> None:
        with self.db:
            self.db.execute(
                "UPDATE validation SET state = 'stopped', stopped_because = ? WHERE state = 'running' "
                "AND (baseline_of_run = ? OR validation_of_round IN (SELECT id FROM round WHERE run_id = ?))",
                (because, run_id, run_id),
            )

    def stop_running_validations(self, because: str) -> int:
        with self.db:
            stopped = self.db.execute(
                "UPDATE validation SET state = 'stopped', stopped_because = ? WHERE state = 'running'",
                (because,),
            )
        return stopped.rowcount

    def read_validation(self, owner: str, owner_key: object) -> dict | None:
        row = self.db.execute(f"SELECT * FROM validation WHERE {owner} = ?", (owner_key,)).fetchone()
        if row is None:
            return None
        report = dict(row)
        report["digest"] = None if report["digest"] is None else json.loads(report["digest"])
        report["results"] = self.read_results(report["id"])
        return report

    def open_validation_report(
        self,
        name: str,
        pass_criteria: str,
        instruction_tested: str,
        review_standard_used: str | None,
    ) -> int:
        return self.open_validation("report_of_service", name, pass_criteria, instruction_tested, review_standard_used)

    def read_validation_report(self, name: str) -> dict | None:
        return self.read_validation("report_of_service", name)

    def read_results(self, validation_id: int) -> list[dict]:
        rows = self.db.execute(
            "SELECT challenge.number, challenge.expected_output, result.* "
            "FROM result JOIN challenge ON challenge.id = result.challenge_id "
            "WHERE result.validation_id = ? ORDER BY challenge.number",
            (validation_id,),
        )
        results = []
        for row in rows:
            result = {
                "number": row["number"],
                "expected_output": json.loads(row["expected_output"]),
                "answer": None if row["answer"] is None else json.loads(row["answer"]),
                "passed": bool(row["passed"]),
                "why": row["why"],
                "fields_that_differ": json.loads(row["fields_that_differ"]),
            }
            if row["review_verdict"] is not None:
                result["review_verdict"] = row["review_verdict"]
                result["review_explanation"] = row["review_explanation"]
                result["review_failed_fields"] = json.loads(row["review_failed_fields"])
                result["review_standard_gap"] = row["review_standard_gap"]
            results.append(result)
        return results

    def open_steering_run(
        self,
        name: str,
        pass_criteria: str,
        round_limit: int,
        knowledge: str | None,
        starting_instruction: str | None,
        starting_written_by: str | None,
    ) -> int:
        with self.db:
            self.db.execute("DELETE FROM steering_run WHERE service_name = ?", (name,))
            added = self.db.execute(
                "INSERT INTO steering_run (service_name, state, pass_criteria, round_limit, knowledge, "
                "starting_instruction, starting_written_by, started_at) VALUES (?, 'waiting', ?, ?, ?, ?, ?, ?)",
                (name, pass_criteria, round_limit, knowledge, starting_instruction, starting_written_by, now()),
            )
        return added.lastrowid

    def read_steering_run(self, name: str) -> dict | None:
        row = self.db.execute("SELECT * FROM steering_run WHERE service_name = ?", (name,)).fetchone()
        return None if row is None else dict(row)

    def read_run(self, run_id: int) -> dict | None:
        row = self.db.execute("SELECT * FROM steering_run WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else dict(row)

    def read_runs_that_have_not_ended(self) -> list[dict]:
        rows = self.db.execute("SELECT * FROM steering_run WHERE state != 'ended' ORDER BY started_at, id")
        return [dict(row) for row in rows]

    def begin_run(self, run_id: int) -> None:
        with self.db:
            self.db.execute("UPDATE steering_run SET state = 'running' WHERE id = ?", (run_id,))

    def set_run_review_standard(self, run_id: int, review_standard: str) -> None:
        with self.db:
            self.db.execute(
                "UPDATE steering_run SET review_standard_used = ? WHERE id = ?",
                (review_standard, run_id),
            )

    def end_run(
        self,
        run: dict,
        ending: str,
        kept_round: int | None,
        failed_because: str | None,
        instruction: str | None,
        written_by: str | None,
    ) -> None:
        with self.db:
            self.db.execute(
                "UPDATE service SET instruction = ?, instruction_written_by = ? WHERE name = ?",
                (instruction, written_by, run["service_name"]),
            )
            self.db.execute(
                "UPDATE steering_run SET state = 'ended', ending = ?, kept_round = ?, failed_because = ? WHERE id = ?",
                (ending, kept_round, failed_because, run["id"]),
            )

    def add_round(self, run_id: int, number: int) -> int:
        with self.db:
            added = self.db.execute(
                "INSERT INTO round (run_id, number, step) VALUES (?, ?, 1)",
                (run_id, number),
            )
        return added.lastrowid

    def set_round_step(self, round_id: int, step: int) -> None:
        with self.db:
            self.db.execute("UPDATE round SET step = ? WHERE id = ?", (step, round_id))

    def save_round_instruction(self, round_id: int, name: str, instruction: str) -> None:
        with self.db:
            self.db.execute("UPDATE round SET instruction = ?, step = 2 WHERE id = ?", (instruction, round_id))
            self.db.execute(
                "UPDATE service SET instruction = ?, instruction_written_by = 'steering' WHERE name = ?",
                (instruction, name),
            )

    def set_round_diagnosis(self, round_id: int, diagnosis: dict) -> None:
        with self.db:
            self.db.execute(
                "UPDATE round SET diagnosis = ? WHERE id = ?",
                (json.dumps(diagnosis, ensure_ascii=False), round_id),
            )

    def read_rounds(self, run_id: int) -> list[dict]:
        rows = self.db.execute("SELECT * FROM round WHERE run_id = ? ORDER BY number", (run_id,))
        rounds = []
        for row in rows:
            one_round = dict(row)
            one_round["diagnosis"] = None if row["diagnosis"] is None else json.loads(row["diagnosis"])
            rounds.append(one_round)
        return rounds

    def write_review_standard(self, name: str, review_standard: str, written_by: str) -> None:
        with self.db:
            self.db.execute(
                "UPDATE service SET review_standard = ?, review_standard_written_by = ? WHERE name = ?",
                (review_standard, written_by, name),
            )

    def delete_service(self, name: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM service WHERE name = ?", (name,))

    def run_going(self, name: str) -> bool:
        steering = self.db.execute(
            "SELECT 1 FROM steering_run WHERE service_name = ? AND state != 'ended'", (name,)
        ).fetchone()
        validation = self.db.execute(
            "SELECT 1 FROM validation WHERE report_of_service = ? AND state = 'running'", (name,)
        ).fetchone()
        return steering is not None or validation is not None
