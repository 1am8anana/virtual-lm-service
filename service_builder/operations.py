import asyncio

from service_builder import run_a_service, schemas, steering_report, validation
from service_builder.call_checks import CallChecks, no_such_proposal
from service_builder.failure import Failure
from service_builder.refusal import Refusal
from service_builder.run_a_service import Answer, RunAService
from service_builder.steering_engine import SteeringEngine
from service_builder.store import Store
from service_builder.trainer import Trainer
from service_builder.validation import Validation

SPEC_FIELDS = ("name", "status", "description", "request_schema", "response_schema")
PROPOSAL_FIELDS = ("id", "service_name", "description", "request_schema", "response_schema", "state", "unsaved_edits")
INSTRUCTION_FIELDS = ("name", "instruction", "instruction_written_by")
REVIEW_STANDARD_FIELDS = ("name", "review_standard", "review_standard_written_by")
TRAINER_FAILED = "trainer_failed"
CHALLENGE_FIELDS = ("number", "input", "expected_output")
FIRST_ROWS_SHOWN = 5
NO_VALIDATION_REPORT = "no_validation_report"


def shown(challenges: list[dict]) -> list[dict]:
    return [{field: challenge[field] for field in CHALLENGE_FIELDS} for challenge in challenges]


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
    def __init__(
        self,
        store: Store,
        checks: CallChecks,
        run_a_service: RunAService,
        validation: Validation,
        trainer: Trainer,
        steering_engine: SteeringEngine,
        validate_wait_seconds: float,
        default_round_limit: int,
    ):
        self.store = store
        self.checks = checks
        self.run_a_service = run_a_service
        self.validation = validation
        self.trainer = trainer
        self.steering_engine = steering_engine
        self.validate_wait_seconds = validate_wait_seconds
        self.default_round_limit = default_round_limit

    def after_a_restart(self) -> dict:
        runs = self.steering_engine.after_a_restart()
        validations = self.store.stop_running_validations(validation.THE_SERVER_RESTARTED)
        return {"steering_runs_cut_off": runs, "validations_cut_off": validations}

    def list_services(self) -> dict:
        return {"services": self.store.list_services()}

    def read_spec(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-spec", name)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        return {field: service[field] for field in SPEC_FIELDS}

    def write_spec(
        self,
        name: str,
        description: str | None,
        request_schema: object,
        response_schema: object,
        request_order: list[str] | None = None,
        response_order: list[str] | None = None,
    ) -> dict | Refusal:
        carried = {"request_schema": request_schema, "response_schema": response_schema}
        refusal = self.checks.check("write-spec", name, carried=carried)
        if refusal is not None:
            return refusal
        request_schema = schemas.in_this_order(request_schema, request_order)
        response_schema = schemas.in_this_order(response_schema, response_order)
        saved = self.store.read_service(name)
        if description is None:
            description = "" if saved is None else saved["description"]
        proposal_id = self.store.open_proposal(name, description, request_schema, response_schema)
        return self.proposal_for_the_view(proposal_id)

    def proposal_for_the_view(self, proposal_id: int) -> dict:
        proposal = self.store.read_proposal(proposal_id)
        saved = self.store.read_service(proposal["service_name"])
        return {
            "proposal": {field: proposal[field] for field in PROPOSAL_FIELDS},
            "request_order": schemas.order_of(proposal["request_schema"]),
            "response_order": schemas.order_of(proposal["response_schema"]),
            "saved_spec": None if saved is None else {field: saved[field] for field in SPEC_FIELDS},
            "challenges": self.store.count_challenges(proposal["service_name"]),
        }

    def save_schema(
        self,
        proposal_id: int,
        request_schema: object,
        response_schema: object,
        clear_challenges: bool,
        teammate: str,
        request_order: list[str] | None = None,
        response_order: list[str] | None = None,
    ) -> dict | Refusal:
        proposal = self.store.read_proposal(proposal_id)
        if proposal is None:
            return no_such_proposal(proposal_id)
        name = proposal["service_name"]
        carried = {
            "name": name,
            "proposal_state": proposal["state"],
            "request_schema": request_schema,
            "response_schema": response_schema,
            "clear_challenges": clear_challenges,
        }
        refusal = self.checks.check("save-schema", name, carried=carried)
        if refusal is not None:
            return refusal
        request_schema = schemas.in_this_order(request_schema, request_order)
        response_schema = schemas.in_this_order(response_schema, response_order)
        saved = self.store.read_service(name)
        changes = saved is not None and (
            request_schema != saved["request_schema"] or response_schema != saved["response_schema"]
        )
        cleared = changes and self.store.count_challenges(name) > 0
        self.store.save_spec(proposal, request_schema, response_schema, teammate or "unknown", cleared)
        return {
            "name": name,
            "status": self.store.read_service(name)["status"],
            "request_fields": schemas.count_fields(request_schema),
            "response_fields": schemas.count_fields(response_schema),
            "challenges_cleared": cleared,
        }

    def sync_proposal(self, proposal_id: int, unsaved_edits: object) -> dict | Refusal:
        proposal = self.store.read_proposal(proposal_id)
        if proposal is None:
            return no_such_proposal(proposal_id)
        if unsaved_edits is not None and proposal["state"] == "open":
            self.store.keep_unsaved_edits(proposal_id, unsaved_edits)
            proposal = self.store.read_proposal(proposal_id)
        return {
            "proposal_id": proposal_id,
            "state": proposal["state"],
            "unsaved_edits": proposal["unsaved_edits"],
        }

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
            "first_rows": shown(challenges[:FIRST_ROWS_SHOWN]),
            "replaced": removed["replaced"],
            "validation_report_removed": removed["validation_report_removed"],
            "steering_run_removed": removed["steering_run_removed"],
        }

    def read_challenges(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-challenges", name)
        if refusal is not None:
            return refusal
        return {"name": name, "challenges": shown(self.store.read_challenges(name))}

    async def write_review_standard(
        self,
        name: str,
        standard: str | None,
        knowledge: str | None,
    ) -> dict | Refusal | Failure:
        refusal = self.checks.check("write-review-standard", name, carried=standard)
        if refusal is not None:
            return refusal
        if standard is not None:
            self.store.write_review_standard(name, standard, written_by="chat_side")
            return self.read_review_standard(name)
        service = self.store.read_service(name)
        challenges = self.store.read_challenges(name)
        answer = await self.trainer.write_review_standard(service, challenges, knowledge)
        if answer.value is None:
            return Failure(
                failure=TRAINER_FAILED,
                what=f"The trainer could not write a review standard for `{name}`.",
                why=answer.went_wrong,
                next_step="Nothing was saved. Try again, or ask the user for their own rules and pass them as `standard`.",
            )
        refusal = self.checks.check("write-review-standard", name, carried=standard)
        if refusal is not None:
            return refusal
        self.store.write_review_standard(name, answer.value, written_by="trainer")
        return self.read_review_standard(name)

    def read_review_standard(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-review-standard", name)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        return {field: service[field] for field in REVIEW_STANDARD_FIELDS}

    async def validate(self, name: str, pass_criteria: str) -> dict | Refusal:
        refusal = self.checks.check("validate", name, carried=pass_criteria)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        challenges = self.store.read_challenges(name)
        task = self.validation.start_report(service, challenges, pass_criteria)
        await asyncio.wait({task}, timeout=self.validate_wait_seconds)
        return self.validation_report(name)

    def read_validation_report(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-validation-report", name)
        if refusal is not None:
            return refusal
        return self.validation_report(name)

    def validation_report(self, name: str) -> dict:
        report = self.store.read_validation_report(name)
        if report is None:
            return {"name": name, "state": NO_VALIDATION_REPORT}
        answer = {
            "name": name,
            "state": report["state"],
            "pass_criteria": report["pass_criteria"],
            "started_at": report["started_at"],
        }
        if report["state"] == "running":
            answer["batches_done"] = report["batches_done"]
            answer["batches_total"] = report["batches_total"]
        if report["state"] == "stopped":
            answer["stopped_because"] = report["stopped_because"]
        if report["state"] == "finished":
            answer["instruction_tested"] = report["instruction_tested"]
            answer["review_standard_used"] = report["review_standard_used"]
            answer["digest"] = report["digest"]
            answer["results"] = report["results"]
        return answer

    def steering(
        self,
        name: str,
        pass_criteria: str,
        round_limit: int | None,
        knowledge: str | None,
    ) -> dict | Refusal:
        refusal = self.checks.check("steering", name, carried=pass_criteria)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        run_id = self.store.open_steering_run(
            name=name,
            pass_criteria=pass_criteria,
            round_limit=round_limit or self.default_round_limit,
            knowledge=knowledge,
            starting_instruction=service["instruction"],
            starting_written_by=service["instruction_written_by"],
        )
        self.steering_engine.start(run_id)
        return steering_report.the_run(self.store, self.store.read_run(run_id))

    async def stop_steering(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("stop-steering", name)
        if refusal is not None:
            return refusal
        run = self.store.read_steering_run(name)
        if run is None:
            return {"name": name, "state": steering_report.NO_STEERING_RUN}
        await self.steering_engine.stop(run["id"])
        return steering_report.the_run(self.store, self.store.read_run(run["id"]))

    def poll_steering(self, run_id: int, name: str) -> dict:
        run = self.store.read_run(run_id)
        if run is None:
            return steering_report.a_run_that_is_gone(self.store, run_id, name)
        return steering_report.the_run(self.store, run)

    def read_steering_report(self, name: str, round_number: int | None) -> dict | Refusal:
        refusal = self.checks.check("read-steering-report", name)
        if refusal is not None:
            return refusal
        run = self.store.read_steering_run(name)
        if run is None:
            return {"name": name, "state": steering_report.NO_STEERING_RUN}
        if round_number is None:
            return steering_report.the_run(self.store, run)
        return steering_report.one_round(self.store, run, round_number)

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
