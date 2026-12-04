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
            response = json.loads(reply.text)
        except ValueError:
            return Answer(failure=NO_USABLE_ANSWER, detail="The answer is not JSON.")
        problems = schemas.problems(response, response_schema)
        if problems:
            detail = "The answer does not fit the response schema: " + "; ".join(problems) + "."
            return Answer(failure=NO_USABLE_ANSWER, detail=detail)
        return Answer(response=response)
