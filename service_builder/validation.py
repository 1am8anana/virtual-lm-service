import asyncio
import logging
from dataclasses import dataclass, field

from service_builder import reviewers, run_a_service, schemas
from service_builder.reviewers import BatchOutcome, Reviewers
from service_builder.run_a_service import Answer, RunAService
from service_builder.store import Store

log = logging.getLogger("service_builder.validation")

REVIEW = "review"

EXACT_MATCH = "exact_match"
NOT_AN_EXACT_MATCH = "not_an_exact_match"
NO_USABLE_ANSWER = "no_usable_answer"
REVIEWERS_VERDICT = "reviewers_verdict"
EARLIER_VERDICT_KEPT = "earlier_verdict_kept"
REVIEW_COULD_NOT_BE_COMPLETED = "review_could_not_be_completed"

REPORT_OF_SERVICE = "report_of_service"
BASELINE_OF_RUN = "baseline_of_run"
VALIDATION_OF_ROUND = "validation_of_round"

THE_SERVER_RESTARTED = "The server restarted while the validation was running."


@dataclass(frozen=True)
class Outcome:
    stopped_because: str | None = None
    digest: dict | None = None
    results: list = field(default_factory=list)


def same_values_in_any_order(answer: object, expected: object) -> bool:
    if not isinstance(answer, list) or not isinstance(expected, list):
        return answer == expected
    return len(answer) == len(expected) and all(value in expected for value in answer)


def fields_that_differ(answer: object, expected_output: object, order_does_not_count: list[str] = ()) -> list[str]:
    if not isinstance(answer, dict) or not isinstance(expected_output, dict):
        return []
    names = list(expected_output) + [name for name in answer if name not in expected_output]
    missing = object()
    differ = []
    for name in names:
        mine, expected = answer.get(name, missing), expected_output.get(name, missing)
        same = same_values_in_any_order(mine, expected) if name in order_does_not_count else mine == expected
        if not same:
            differ.append(name)
    return differ


def is_an_exact_match(answer: object, expected_output: object, order_does_not_count: list[str]) -> bool:
    if isinstance(answer, dict) and isinstance(expected_output, dict):
        return not fields_that_differ(answer, expected_output, order_does_not_count)
    return answer == expected_output


def judge(challenge: dict, answer: Answer, order_does_not_count: list[str] = ()) -> dict:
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
    if is_an_exact_match(answer.response, challenge["expected_output"], order_does_not_count):
        result["passed"] = True
        result["why"] = EXACT_MATCH
        return result
    result["why"] = NOT_AN_EXACT_MATCH
    result["fields_that_differ"] = fields_that_differ(
        answer.response, challenge["expected_output"], order_does_not_count
    )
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


def earlier_verdict(result: dict, earlier_results: list[dict]) -> dict | None:
    for earlier in earlier_results:
        same_challenge = earlier["number"] == result["number"]
        same_answer = earlier["answer"] == result["answer"]
        if same_challenge and same_answer and "review_verdict" in earlier:
            return {
                "verdict": earlier["review_verdict"],
                "explanation": earlier["review_explanation"],
                "failed_fields": earlier["review_failed_fields"],
                "standard_gap": earlier["review_standard_gap"],
            }
    return None


def keep_earlier_verdicts(results: list[dict], earlier_results: list[dict]) -> None:
    for result in results:
        if result["why"] != NOT_AN_EXACT_MATCH:
            continue
        review = earlier_verdict(result, earlier_results)
        if review is not None:
            result["review"] = review
            result["passed"] = review["verdict"] == "pass"
            result["why"] = EARLIER_VERDICT_KEPT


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
        review_standard = service["review_standard"] if pass_criteria == REVIEW else None
        validation_id = self.store.open_validation(
            REPORT_OF_SERVICE,
            service["name"],
            pass_criteria,
            service["instruction"],
            review_standard,
        )
        task = asyncio.create_task(self.carry_report(validation_id, service, challenges, pass_criteria, review_standard))
        self.going.add(task)
        task.add_done_callback(self.going.discard)
        return task

    async def carry_report(
        self,
        validation_id: int,
        service: dict,
        challenges: list[dict],
        pass_criteria: str,
        review_standard: str | None,
    ) -> None:
        try:
            await self.run(validation_id, service["instruction"], service, challenges, pass_criteria, review_standard)
        except Exception as error:
            log.exception("validation %s broke", validation_id)
            self.store.stop_validation(validation_id, f"The validation broke inside the server: {error}")

    async def validate_for_a_run(
        self,
        owner: str,
        owner_key: int,
        instruction: str,
        service: dict,
        challenges: list[dict],
        pass_criteria: str,
        review_standard: str | None,
        earlier_results: list[dict],
        when_the_judging_begins=None,
    ) -> Outcome:
        validation_id = self.store.open_validation(owner, owner_key, pass_criteria, instruction, review_standard)
        return await self.run(
            validation_id,
            instruction,
            service,
            challenges,
            pass_criteria,
            review_standard,
            earlier_results,
            when_the_judging_begins,
        )

    async def run(
        self,
        validation_id: int,
        instruction: str,
        service: dict,
        challenges: list[dict],
        pass_criteria: str,
        review_standard: str | None,
        earlier_results: list[dict] = (),
        when_the_judging_begins=None,
    ) -> Outcome:
        order_does_not_count = schemas.lists_that_take_no_value_twice(service["response_schema"])
        results = []
        for challenge in challenges:
            answer = await self.run_a_service.run(instruction, challenge["input"], service["response_schema"])
            if answer.failure == run_a_service.WORKER_NOT_REACHED:
                return self.stop(validation_id, f"The worker could not be reached. {answer.detail}")
            results.append(judge(challenge, answer, order_does_not_count))
        if when_the_judging_begins is not None:
            when_the_judging_begins()
        if pass_criteria == REVIEW:
            keep_earlier_verdicts(results, earlier_results)
            not_reached = await self.review(validation_id, review_standard, service, challenges, results)
            if not_reached is not None:
                return self.stop(validation_id, f"A reviewer could not be reached. {not_reached}")
        digest = build_digest(results)
        self.store.finish_validation(validation_id, results, digest)
        return Outcome(digest=digest, results=results)

    def stop(self, validation_id: int, because: str) -> Outcome:
        self.store.stop_validation(validation_id, because)
        return Outcome(stopped_because=because)

    async def review(
        self,
        validation_id: int,
        review_standard: str,
        service: dict,
        challenges: list[dict],
        results: list[dict],
    ) -> str | None:
        waiting = [result for result in results if result["why"] == NOT_AN_EXACT_MATCH]
        batches = batches_of(waiting, self.most_results_for_one_reviewer)
        self.store.set_batches_total(validation_id, len(batches))
        by_number = {challenge["number"]: challenge for challenge in challenges}

        def judged(batch: list[dict]):
            return self.review_one_batch(validation_id, review_standard, service["response_schema"], batch, by_number)

        outcomes = [await judged(batch) for batch in batches[:1]]
        if outcomes and outcomes[0].kind != reviewers.NOT_REACHED:
            outcomes.extend(await asyncio.gather(*(judged(batch) for batch in batches[1:])))
        for outcome in outcomes:
            if outcome.kind == reviewers.NOT_REACHED:
                return outcome.detail
        for batch, outcome in zip(batches, outcomes):
            take_the_verdicts(batch, outcome)
        return None

    async def review_one_batch(
        self,
        validation_id: int,
        review_standard: str,
        response_schema: dict,
        batch: list[dict],
        by_number: dict,
    ) -> BatchOutcome:
        given = [for_the_reviewer(result, by_number[result["number"]]) for result in batch]
        outcome = await self.reviewers.review(review_standard, response_schema, given)
        self.store.add_batch_done(validation_id)
        return outcome
