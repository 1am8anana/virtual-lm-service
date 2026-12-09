import json
from dataclasses import dataclass

from service_builder import schemas, worker_client
from service_builder.worker_client import WorkerClient

WORKER_NOT_REACHED = "worker_not_reached"
NO_USABLE_ANSWER = "no_usable_answer"


@dataclass(frozen=True)
class Answer:
    response: object = None
    failure: str | None = None
    detail: str = ""


def each_value_once(values: list) -> list:
    first_of_each = {}
    for value in values:
        first_of_each.setdefault(json.dumps(value, sort_keys=True), value)
    return list(first_of_each.values())


def with_no_value_twice(response: object, response_schema: dict) -> object:
    if not isinstance(response, dict):
        return response
    cleaned = dict(response)
    for name in schemas.lists_that_take_no_value_twice(response_schema):
        if isinstance(cleaned.get(name), list):
            cleaned[name] = each_value_once(cleaned[name])
    return cleaned


class RunAService:
    def __init__(self, worker: WorkerClient):
        self.worker = worker

    async def run(self, instruction: str, request: object, response_schema: dict) -> Answer:
        request_text = json.dumps(request, ensure_ascii=False)
        reply = await self.worker.ask(instruction, request_text, response_schema)
        if reply.outcome == worker_client.NOT_REACHED:
            return Answer(failure=WORKER_NOT_REACHED, detail=reply.detail)
        if reply.outcome == worker_client.TOO_LATE:
            return Answer(failure=NO_USABLE_ANSWER, detail="The answer did not come within the time limit.")
        if reply.outcome == worker_client.CUT_OFF:
            return Answer(failure=NO_USABLE_ANSWER, detail="The answer was cut off before it was complete.")
        try:
            response = with_no_value_twice(json.loads(reply.text), response_schema)
        except ValueError:
            return Answer(failure=NO_USABLE_ANSWER, detail="The answer is not JSON.")
        problems = schemas.problems(response, response_schema)
        if problems:
            detail = "The answer does not fit the response schema: " + "; ".join(problems) + "."
            return Answer(failure=NO_USABLE_ANSWER, detail=detail)
        return Answer(response=response)
