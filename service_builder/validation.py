import asyncio
import logging

from service_builder import run_a_service
from service_builder.run_a_service import Answer, RunAService
from service_builder.store import Store

log = logging.getLogger("service_builder.validation")

EXACT_MATCH = "exact_match"
NOT_AN_EXACT_MATCH = "not_an_exact_match"
NO_USABLE_ANSWER = "no_usable_answer"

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


def build_digest(results: list[dict]) -> dict:
    failed = [result for result in results if not result["passed"]]
    return {
        "passed": len(results) - len(failed),
        "failed": len(failed),
        "total": len(results),
        "failed_challenges": [
            {
                "number": result["number"],
                "why": result["why"],
                "failed_fields": result["fields_that_differ"],
            }
            for result in failed
        ],
    }


class Validation:
    def __init__(self, store: Store, run_a_service: RunAService):
        self.store = store
        self.run_a_service = run_a_service
        self.going: set[asyncio.Task] = set()

    def start_report(self, service: dict, challenges: list[dict], pass_criteria: str) -> asyncio.Task:
        validation_id = self.store.open_validation_report(
            name=service["name"],
            pass_criteria=pass_criteria,
            instruction_tested=service["instruction"],
            review_standard_used=None,
        )
        task = asyncio.create_task(self.carry(validation_id, service, challenges))
        self.going.add(task)
        task.add_done_callback(self.going.discard)
        return task

    async def carry(self, validation_id: int, service: dict, challenges: list[dict]) -> None:
        try:
            await self.run(validation_id, service, challenges)
        except Exception as error:
            log.exception("validation %s broke", validation_id)
            self.store.stop_validation(validation_id, f"The validation broke inside the server: {error}")

    async def run(self, validation_id: int, service: dict, challenges: list[dict]) -> None:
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
        self.store.finish_validation(validation_id, results, build_digest(results))
