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
            "SELECT number, input, expected_output FROM challenge WHERE service_name = ? ORDER BY number",
            (name,),
        )
        return [
            {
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
