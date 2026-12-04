import json

from service_builder import worker_client
from service_builder.worker_client import WorkerReply


def answered(response: object) -> WorkerReply:
    return WorkerReply(worker_client.ANSWERED, text=json.dumps(response))


class StandInWorker:
    def __init__(self):
        self.replies: list[WorkerReply] = []
        self.asked: list[dict] = []

    def will_reply(self, reply: WorkerReply) -> None:
        self.replies.append(reply)

    async def ask(self, instruction: str, request_text: str, response_schema: dict) -> WorkerReply:
        self.asked.append(
            {
                "instruction": instruction,
                "request_text": request_text,
                "response_schema": response_schema,
            }
        )
        return self.replies.pop(0)
