import asyncio
import json

from service_builder import claude_api_client, worker_client
from service_builder.claude_api_client import ClaudeReply, Given, Limits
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

    async def ask(
        self, role: str, model: str, rules: str, given: Given, answer_schema: dict, limits: Limits
    ) -> ClaudeReply:
        parts = [*given.again_in_later_calls, given.in_this_call_only or {}]
        self.asked.append(
            {
                "role": role,
                "model": model,
                "rules": rules,
                "given": {name: value for part in parts for name, value in part.items()},
                "again_in_later_calls": given.again_in_later_calls,
                "in_this_call_only": given.in_this_call_only,
                "limits": limits,
            }
        )
        if self.before_it_answers is not None:
            self.before_it_answers()
        return self.replies.pop(0)


class StandInWorker:
    def __init__(self):
        self.replies: list[WorkerReply] = []
        self.asked: list[dict] = []
        self.gate: asyncio.Event | None = None
        self.answers_before_the_hold = 0
        self.holding = False

    def hold_every_answer(self) -> None:
        self.hold_after(0)

    def hold_after(self, answers: int) -> None:
        self.gate = asyncio.Event()
        self.answers_before_the_hold = answers

    def let_the_answers_go(self) -> None:
        self.gate.set()
        self.holding = False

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
        if self.gate is not None and len(self.asked) > self.answers_before_the_hold:
            self.holding = True
            await self.gate.wait()
        return self.replies.pop(0)


def diagnosed(summary: str = "Some challenges failed.") -> ClaudeReply:
    answer = {
        "summary": summary,
        "findings": [{"challenge": 1, "finding": "The instruction gave no rule for it."}],
        "planned_change": "Add the missing rule.",
    }
    return ClaudeReply(claude_api_client.ENDED_NORMALLY, text=json.dumps(answer))
