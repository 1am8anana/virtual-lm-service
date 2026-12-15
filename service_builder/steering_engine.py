import asyncio
import logging

from service_builder import validation
from service_builder.store import Store
from service_builder.trainer import Trainer
from service_builder.validation import Validation

log = logging.getLogger("service_builder.steering_engine")

NOTHING_TO_DO = "nothing_to_do"
ALL_PASSED = "all_passed"
ROUND_LIMIT_REACHED = "round_limit_reached"
NO_IMPROVEMENT = "no_improvement"
STOPPED = "stopped"
FAILED = "failed"

THE_SERVER_RESTARTED = "The server restarted while the run was going."
THE_RUN_WAS_STOPPED = "The steering run was stopped."


class SteeringEngine:
    def __init__(self, store: Store, validation: Validation, trainer: Trainer):
        self.store = store
        self.validation = validation
        self.trainer = trainer
        self.turn = asyncio.Lock()
        self.going: dict[int, asyncio.Task] = {}
        self.asked_to_stop: set[int] = set()

    def start(self, run_id: int) -> asyncio.Task:
        task = asyncio.create_task(self.carry(run_id))
        self.going[run_id] = task
        task.add_done_callback(lambda done: self.going.pop(run_id, None))
        return task

    async def stop(self, run_id: int) -> None:
        task = self.going.get(run_id)
        if task is None:
            return
        self.asked_to_stop.add(run_id)
        task.cancel()
        await asyncio.wait([task])

    def after_a_restart(self) -> int:
        cut_off = self.store.read_runs_that_have_not_ended()
        for run in cut_off:
            self.fail(run, THE_SERVER_RESTARTED)
        return len(cut_off)

    async def carry(self, run_id: int) -> None:
        try:
            async with self.turn:
                run = self.store.read_run(run_id)
                try:
                    await self.run(run)
                except Exception as error:
                    log.exception("steering run %s broke", run_id)
                    self.fail(run, f"The run broke inside the server: {error}")
        except asyncio.CancelledError:
            if run_id not in self.asked_to_stop:
                raise
            self.asked_to_stop.discard(run_id)
            self.end_a_stopped_run(self.store.read_run(run_id))

    def end_a_stopped_run(self, run: dict) -> None:
        log.info("steering run %s of %s was stopped", run["id"], run["service_name"])
        self.store.stop_validations_of_run(run["id"], THE_RUN_WAS_STOPPED)
        self.end(run, STOPPED, kept_round=self.best_finished_round(run["id"]))

    def best_finished_round(self, run_id: int) -> int | None:
        best_round = None
        most_passed = -1
        baseline = self.store.read_validation(validation.BASELINE_OF_RUN, run_id)
        if baseline is not None and baseline["state"] == "finished":
            most_passed = baseline["digest"]["passed"]
        for one in self.store.read_rounds(run_id):
            its_validation = self.store.read_validation(validation.VALIDATION_OF_ROUND, one["id"])
            if its_validation is None or its_validation["state"] != "finished":
                continue
            if its_validation["digest"]["passed"] > most_passed:
                best_round = one["number"]
                most_passed = its_validation["digest"]["passed"]
        return best_round

    async def run(self, run: dict) -> None:
        name = run["service_name"]
        self.store.begin_run(run["id"])
        service = self.store.read_service(name)
        challenges = self.store.read_challenges(name)

        review_standard = None
        if run["pass_criteria"] == validation.REVIEW:
            review_standard = service["review_standard"]
            if not review_standard:
                answer = await self.trainer.write_review_standard(service, challenges, run["knowledge"])
                if answer.value is None:
                    return self.fail(run, f"The trainer could not write the review standard. {answer.went_wrong}")
                review_standard = answer.value
                self.store.write_review_standard(name, review_standard, written_by="trainer")
            self.store.set_run_review_standard(run["id"], review_standard)

        best_round = None
        most_passed = -1
        if run["starting_instruction"]:
            outcome = await self.validation.validate_for_a_run(
                validation.BASELINE_OF_RUN,
                run["id"],
                run["starting_instruction"],
                service,
                challenges,
                run["pass_criteria"],
                review_standard,
                earlier_results=[],
            )
            if outcome.stopped_because is not None:
                return self.fail(run, outcome.stopped_because)
            if outcome.digest["failed"] == 0:
                return self.end(run, NOTHING_TO_DO, kept_round=None)
            most_passed = outcome.digest["passed"]

        for number in range(1, run["round_limit"] + 1):
            round_id = self.store.add_round(run["id"], number)
            record = self.record_of_the_earlier_rounds(run["id"])
            answer = await self.trainer.write_instruction(service, challenges, run["knowledge"], review_standard, record)
            if answer.value is None:
                return self.fail(run, f"The trainer could not write an instruction in round {number}. {answer.went_wrong}")
            instruction = answer.value

            self.store.save_round_instruction(round_id, name, instruction)

            self.store.set_round_step(round_id, 3)
            outcome = await self.validation.validate_for_a_run(
                validation.VALIDATION_OF_ROUND,
                round_id,
                instruction,
                service,
                challenges,
                run["pass_criteria"],
                review_standard,
                earlier_results=self.results_of_the_earlier_validations(run["id"]),
                when_the_judging_begins=lambda: self.store.set_round_step(round_id, 4),
            )
            if outcome.stopped_because is not None:
                return self.fail(run, outcome.stopped_because)

            self.store.set_round_step(round_id, 5)
            answer = await self.trainer.diagnose(
                service,
                challenges,
                run["knowledge"],
                review_standard,
                record,
                instruction,
                outcome.digest,
            )
            if answer.value is None:
                return self.fail(run, f"The trainer could not diagnose round {number}. {answer.went_wrong}")
            self.store.set_round_diagnosis(round_id, answer.value)

            if outcome.digest["passed"] > most_passed:
                best_round = number
                most_passed = outcome.digest["passed"]
            if outcome.digest["failed"] == 0:
                return self.end(run, ALL_PASSED, kept_round=number)

        if best_round is None:
            return self.end(run, NO_IMPROVEMENT, kept_round=None)
        return self.end(run, ROUND_LIMIT_REACHED, kept_round=best_round)

    def record_of_the_earlier_rounds(self, run_id: int) -> dict:
        record = {"baseline": None, "rounds": []}
        baseline = self.store.read_validation(validation.BASELINE_OF_RUN, run_id)
        if baseline is not None and baseline["state"] == "finished":
            record["baseline"] = {
                "instruction": baseline["instruction_tested"],
                "passed": baseline["digest"]["passed"],
                "total": baseline["digest"]["total"],
                "digest": baseline["digest"],
            }
        for earlier in self.store.read_rounds(run_id):
            its_validation = self.store.read_validation(validation.VALIDATION_OF_ROUND, earlier["id"])
            if earlier["diagnosis"] is None or its_validation is None:
                continue
            record["rounds"].append(
                {
                    "number": earlier["number"],
                    "instruction": earlier["instruction"],
                    "passed": its_validation["digest"]["passed"],
                    "total": its_validation["digest"]["total"],
                    "diagnosis": earlier["diagnosis"],
                }
            )
        return record

    def results_of_the_earlier_validations(self, run_id: int) -> list[dict]:
        results = []
        baseline = self.store.read_validation(validation.BASELINE_OF_RUN, run_id)
        if baseline is not None:
            results.extend(baseline["results"])
        for earlier in self.store.read_rounds(run_id):
            its_validation = self.store.read_validation(validation.VALIDATION_OF_ROUND, earlier["id"])
            if its_validation is not None:
                results.extend(its_validation["results"])
        return results

    def end(self, run: dict, ending: str, kept_round: int | None) -> None:
        if kept_round is None:
            return self.store.end_run(
                run,
                ending,
                kept_round=None,
                failed_because=None,
                instruction=run["starting_instruction"],
                written_by=run["starting_written_by"],
            )
        kept = [one for one in self.store.read_rounds(run["id"]) if one["number"] == kept_round][0]
        self.store.end_run(
            run,
            ending,
            kept_round=kept_round,
            failed_because=None,
            instruction=kept["instruction"],
            written_by="steering",
        )

    def fail(self, run: dict, because: str) -> None:
        log.info("steering run %s of %s failed: %s", run["id"], run["service_name"], because)
        self.store.end_run(
            run,
            FAILED,
            kept_round=None,
            failed_because=because,
            instruction=run["starting_instruction"],
            written_by=run["starting_written_by"],
        )
