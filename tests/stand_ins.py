import asyncio
import json

from service_builder import claude_api_client, worker_client
from service_builder.claude_api_client import ClaudeReply
from service_builder.worker_client import WorkerReply


def answered(response: object) -> WorkerReply:
    return WorkerReply(worker_client.ANSWERED, text=json.dumps(response))


def wrote(field: str, text: str) -> ClaudeReply:
    return ClaudeReply(claude_api_client.ENDED_NORMALLY, text=json.dumps({field: text}))


def reviewed(entries: list[dict]) -> ClaudeReply:
    return ClaudeReply(claude_api_client.ENDED_NORMALLY, text=json.dumps({"reviews": entries}))


def review(challenge: int, verdict: str, failed_fields: list[str], standard_gap: str | None = None) -> dict:
    return {
        "challenge": challenge,
        "explanation": f"Explanation for challenge {challenge}.",
        "failed_fields": failed_fields,
        "standard_gap": standard_gap,
        "verdict": verdict,
    }


class StandInClaude:
    def __init__(self):
        self.replies: list[ClaudeReply] = []
        self.asked: list[dict] = []
        self.before_it_answers = None

    def will_reply(self, reply: ClaudeReply) -> None:
        self.replies.append(reply)

    async def ask(self, role: str, model: str, rules: str, given: dict, answer_schema: dict) -> ClaudeReply:
        self.asked.append({"role": role, "model": model, "rules": rules, "given": given})
        if self.before_it_answers is not None:
            self.before_it_answers()
        return self.replies.pop(0)


class StandInWorker:
    def __init__(self):
        self.replies: list[WorkerReply] = []
        self.asked: list[dict] = []
        self.gate: asyncio.Event | None = None

    def hold_every_answer(self) -> None:
        self.gate = asyncio.Event()

    def let_the_answers_go(self) -> None:
        self.gate.set()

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
        if self.gate is not None:
            await self.gate.wait()
        return self.replies.pop(0)
