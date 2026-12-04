from service_builder import run_a_service
from service_builder.call_checks import CallChecks
from service_builder.failure import Failure
from service_builder.refusal import Refusal
from service_builder.run_a_service import Answer, RunAService
from service_builder.store import Store

SPEC_FIELDS = ("name", "status", "description", "request_schema", "response_schema")
INSTRUCTION_FIELDS = ("name", "instruction", "instruction_written_by")
FIRST_ROWS_SHOWN = 5


def failure_for_the_caller(name: str, answer: Answer) -> Failure:
    if answer.failure == run_a_service.WORKER_NOT_REACHED:
        return Failure(
            failure=answer.failure,
            what=f"`{name}` could not answer, because the worker could not be reached.",
            why=answer.detail,
            next_step="Try again shortly. If it keeps failing, the worker's llama-cpp needs a look.",
        )
    return Failure(
        failure=answer.failure,
        what=f"`{name}` could not answer, because the worker gave no usable answer.",
        why=answer.detail,
        next_step="Try again. If it keeps happening, improve the instruction.",
    )


class Operations:
    def __init__(self, store: Store, checks: CallChecks, run_a_service: RunAService):
        self.store = store
        self.checks = checks
        self.run_a_service = run_a_service

    def list_services(self) -> dict:
        return {"services": self.store.list_services()}

    def read_spec(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-spec", name)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        return {field: service[field] for field in SPEC_FIELDS}

    def write_instruction(self, name: str, instruction: str) -> dict | Refusal:
        refusal = self.checks.check("write-instruction", name)
        if refusal is not None:
            return refusal
        self.store.write_instruction(name, instruction, written_by="user")
        return self.read_instruction(name)

    def read_instruction(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-instruction", name)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        return {field: service[field] for field in INSTRUCTION_FIELDS}

    def import_challenges(self, name: str, rows: list) -> dict | Refusal:
        refusal = self.checks.check("import-challenges", name, carried=rows)
        if refusal is not None:
            return refusal
        removed = self.store.replace_challenges(name, rows)
        challenges = self.store.read_challenges(name)
        return {
            "name": name,
            "imported": len(challenges),
            "first_rows": challenges[:FIRST_ROWS_SHOWN],
            "replaced": removed["replaced"],
            "validation_report_removed": removed["validation_report_removed"],
            "steering_run_removed": removed["steering_run_removed"],
        }

    def read_challenges(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-challenges", name)
        if refusal is not None:
            return refusal
        return {"name": name, "challenges": self.store.read_challenges(name)}

    async def call_service(self, name: str, request: object) -> dict | Refusal | Failure:
        refusal = self.checks.check("call-service", name, carried=request)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        answer = await self.run_a_service.run(service["instruction"], request, service["response_schema"])
        if answer.failure is not None:
            return failure_for_the_caller(name, answer)
        return {"service": name, "status": service["status"], "response": answer.response}

    def release(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("release", name)
        if refusal is not None:
            return refusal
        self.store.set_status(name, "released")
        return {"name": name, "status": "released"}

    def retire(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("retire", name)
        if refusal is not None:
            return refusal
        self.store.set_status(name, "retired")
        return {"name": name, "status": "retired"}

    def delete(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("delete", name)
        if refusal is not None:
            return refusal
        self.store.delete_service(name)
        return {"name": name, "deleted": True}
