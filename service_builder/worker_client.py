import asyncio
from dataclasses import dataclass

import httpx2

ANSWERED = "answered"
NOT_REACHED = "not_reached"
TOO_LATE = "too_late"
CUT_OFF = "cut_off"

CONNECT_SECONDS = 5.0


@dataclass(frozen=True)
class WorkerReply:
    outcome: str
    text: str = ""
    detail: str = ""


def request_body(instruction: str, request_text: str, response_schema: dict) -> dict:
    return {
        "messages": [
            {"role": "system", "content": instruction},
            {"role": "user", "content": request_text},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "response", "strict": True, "schema": response_schema},
        },
    }


def read_reply(reply: httpx2.Response) -> WorkerReply:
    if reply.status_code != 200:
        return WorkerReply(NOT_REACHED, detail=f"The worker sent the error {reply.status_code} in place of an answer.")
    try:
        choice = reply.json()["choices"][0]
        text = choice["message"]["content"] or ""
        finish_reason = choice["finish_reason"]
    except (ValueError, KeyError, IndexError, TypeError):
        return WorkerReply(NOT_REACHED, detail="The worker sent something that is not an answer.")
    if finish_reason == "length":
        return WorkerReply(CUT_OFF, text=text)
    return WorkerReply(ANSWERED, text=text)


class WorkerClient:
    def __init__(
        self,
        url: str,
        slots: int,
        time_limit_seconds: float,
        transport: httpx2.AsyncBaseTransport | None = None,
    ):
        self.time_limit_seconds = time_limit_seconds
        self.line = asyncio.Semaphore(slots)
        self.http = httpx2.AsyncClient(
            base_url=url,
            timeout=httpx2.Timeout(None, connect=CONNECT_SECONDS),
            transport=transport,
        )

    async def ask(self, instruction: str, request_text: str, response_schema: dict) -> WorkerReply:
        body = request_body(instruction, request_text, response_schema)
        async with self.line:
            try:
                async with asyncio.timeout(self.time_limit_seconds):
                    reply = await self.http.post("/v1/chat/completions", json=body)
            except TimeoutError:
                return WorkerReply(TOO_LATE)
            except httpx2.HTTPError as error:
                return WorkerReply(NOT_REACHED, detail=f"There is no connection to the worker: {error}")
        return read_reply(reply)
