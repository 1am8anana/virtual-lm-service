import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = Path(__file__).parent / "schema.sql"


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

    def open_validation_report(
        self,
        name: str,
        pass_criteria: str,
        instruction_tested: str,
        review_standard_used: str | None,
    ) -> int:
        with self.db:
            self.db.execute("DELETE FROM validation WHERE report_of_service = ?", (name,))
            added = self.db.execute(
                "INSERT INTO validation "
                "(report_of_service, state, pass_criteria, instruction_tested, review_standard_used, started_at) "
                "VALUES (?, 'running', ?, ?, ?, ?)",
                (name, pass_criteria, instruction_tested, review_standard_used, now()),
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

    def stop_running_validation_reports(self, because: str) -> int:
        with self.db:
            stopped = self.db.execute(
                "UPDATE validation SET state = 'stopped', stopped_because = ? "
                "WHERE state = 'running' AND report_of_service IS NOT NULL",
                (because,),
            )
        return stopped.rowcount

    def read_validation_report(self, name: str) -> dict | None:
        row = self.db.execute("SELECT * FROM validation WHERE report_of_service = ?", (name,)).fetchone()
        if row is None:
            return None
        report = dict(row)
        report["digest"] = None if report["digest"] is None else json.loads(report["digest"])
        report["results"] = self.read_results(report["id"])
        return report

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
