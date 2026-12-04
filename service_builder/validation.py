import asyncio
import logging

from service_builder import reviewers, run_a_service
from service_builder.reviewers import BatchOutcome, Reviewers
from service_builder.run_a_service import Answer, RunAService
from service_builder.store import Store

log = logging.getLogger("service_builder.validation")

REVIEW = "review"

EXACT_MATCH = "exact_match"
NOT_AN_EXACT_MATCH = "not_an_exact_match"
NO_USABLE_ANSWER = "no_usable_answer"
REVIEWERS_VERDICT = "reviewers_verdict"
REVIEW_COULD_NOT_BE_COMPLETED = "review_could_not_be_completed"

THE_SERVER_RESTARTED = "The server restarted while the validation was running."


def fields_that_differ(answer: object, expected_output: object) -> list[str]:
    if not isinstance(answer, dict) or not isinstance(expected_output, dict):
        return []
    names = list(expected_output) + [name for name in answer if name not in expected_output]
    missing = object()
    return [name for name in names if answer.get(name, missing) != expected_output.get(name, missing)]


def judge(challenge: dict, answer: Answer) -> dict:
    result = {
        "challenge_id": challenge["id"],
        "number": challenge["number"],
        "answer": answer.response,
        "passed": False,
        "why": NO_USABLE_ANSWER,
        "fields_that_differ": [],
        "review": None,
    }
    if answer.failure is not None:
        return result
    if answer.response == challenge["expected_output"]:
        result["passed"] = True
        result["why"] = EXACT_MATCH
        return result
    result["why"] = NOT_AN_EXACT_MATCH
    result["fields_that_differ"] = fields_that_differ(answer.response, challenge["expected_output"])
    return result


def batches_of(waiting: list[dict], size: int) -> list[list[dict]]:
    return [waiting[start : start + size] for start in range(0, len(waiting), size)]


def for_the_reviewer(result: dict, challenge: dict) -> dict:
    return {
        "challenge": result["number"],
        "input": challenge["input"],
        "expected_output": challenge["expected_output"],
        "worker_result": result["answer"],
        "fields_that_differ": result["fields_that_differ"],
    }


def take_the_verdicts(batch: list[dict], outcome: BatchOutcome) -> None:
    for result in batch:
        if outcome.kind == reviewers.JUDGED:
            review = outcome.reviews[result["number"]]
            result["review"] = review
            result["passed"] = review["verdict"] == "pass"
            result["why"] = REVIEWERS_VERDICT
        else:
            result["why"] = REVIEW_COULD_NOT_BE_COMPLETED


def failed_challenge(result: dict) -> dict:
    if result["review"] is None:
        return {
            "number": result["number"],
            "why": result["why"],
            "failed_fields": result["fields_that_differ"],
        }
    return {
        "number": result["number"],
        "why": result["why"],
        "failed_fields": result["review"]["failed_fields"],
        "explanation": result["review"]["explanation"],
    }


def build_digest(results: list[dict]) -> dict:
    failed = [result for result in results if not result["passed"]]
    reviewed = [result for result in results if result["review"] is not None]
    return {
        "passed": len(results) - len(failed),
        "failed": len(failed),
        "total": len(results),
        "failed_challenges": [failed_challenge(result) for result in failed],
        "standard_gaps": [
            {"number": result["number"], "standard_gap": result["review"]["standard_gap"]}
            for result in reviewed
            if result["review"]["standard_gap"]
        ],
    }


class Validation:
    def __init__(
        self,
        store: Store,
        run_a_service: RunAService,
        reviewers: Reviewers,
        most_results_for_one_reviewer: int,
    ):
        self.store = store
        self.run_a_service = run_a_service
        self.reviewers = reviewers
        self.most_results_for_one_reviewer = most_results_for_one_reviewer
        self.going: set[asyncio.Task] = set()

    def start_report(self, service: dict, challenges: list[dict], pass_criteria: str) -> asyncio.Task:
        validation_id = self.store.open_validation_report(
            name=service["name"],
            pass_criteria=pass_criteria,
            instruction_tested=service["instruction"],
            review_standard_used=service["review_standard"] if pass_criteria == REVIEW else None,
        )
        task = asyncio.create_task(self.carry(validation_id, service, challenges, pass_criteria))
        self.going.add(task)
        task.add_done_callback(self.going.discard)
        return task

    async def carry(self, validation_id: int, service: dict, challenges: list[dict], pass_criteria: str) -> None:
        try:
            await self.run(validation_id, service, challenges, pass_criteria)
        except Exception as error:
            log.exception("validation %s broke", validation_id)
            self.store.stop_validation(validation_id, f"The validation broke inside the server: {error}")

    async def run(self, validation_id: int, service: dict, challenges: list[dict], pass_criteria: str) -> None:
        results = []
        for challenge in challenges:
            answer = await self.run_a_service.run(
                service["instruction"],
                challenge["input"],
                service["response_schema"],
            )
            if answer.failure == run_a_service.WORKER_NOT_REACHED:
                self.store.stop_validation(validation_id, f"The worker could not be reached. {answer.detail}")
                return
            results.append(judge(challenge, answer))
        if pass_criteria == REVIEW:
            reached = await self.review(validation_id, service, challenges, results)
            if not reached:
                return
        self.store.finish_validation(validation_id, results, build_digest(results))

    async def review(self, validation_id: int, service: dict, challenges: list[dict], results: list[dict]) -> bool:
        waiting = [result for result in results if result["why"] == NOT_AN_EXACT_MATCH]
        batches = batches_of(waiting, self.most_results_for_one_reviewer)
        self.store.set_batches_total(validation_id, len(batches))
        by_number = {challenge["number"]: challenge for challenge in challenges}
        outcomes = await asyncio.gather(
            *(self.review_one_batch(validation_id, service, batch, by_number) for batch in batches)
        )
        for outcome in outcomes:
            if outcome.kind == reviewers.NOT_REACHED:
                self.store.stop_validation(validation_id, f"A reviewer could not be reached. {outcome.detail}")
                return False
        for batch, outcome in zip(batches, outcomes):
            take_the_verdicts(batch, outcome)
        return True

    async def review_one_batch(
        self,
        validation_id: int,
        service: dict,
        batch: list[dict],
        by_number: dict,
    ) -> BatchOutcome:
        given = [for_the_reviewer(result, by_number[result["number"]]) for result in batch]
        outcome = await self.reviewers.review(service["review_standard"], service["response_schema"], given)
        self.store.add_batch_done(validation_id)
        return outcome
