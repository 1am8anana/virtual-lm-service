import json
import logging
import os
import time
from dataclasses import dataclass

import anthropic

log = logging.getLogger("service_builder.claude_api_client")

ENDED_NORMALLY = "ended_normally"
NOT_REACHED = "not_reached"
CUT_OFF = "cut_off"
REFUSED = "refused"

MOST_TOKENS_IN_ONE_ANSWER = 16000


@dataclass(frozen=True)
class ClaudeReply:
    outcome: str
    text: str = ""
    detail: str = ""


def outcome_of(stop_reason: str | None) -> str:
    if stop_reason == "end_turn":
        return ENDED_NORMALLY
    if stop_reason == "refusal":
        return REFUSED
    return CUT_OFF


class ClaudeApiClient:
    def __init__(self, time_limit_seconds: float, client: object = None):
        self.time_limit_seconds = time_limit_seconds
        self.client = client

    def connect(self) -> object:
        if self.client is None:
            self.client = anthropic.AsyncAnthropic(timeout=self.time_limit_seconds, max_retries=0)
        return self.client

    async def ask(self, role: str, model: str, rules: str, given: dict, answer_schema: dict) -> ClaudeReply:
        if self.client is None and not os.environ.get("ANTHROPIC_API_KEY"):
            return ClaudeReply(NOT_REACHED, detail="The Claude API key is not set on the server.")
        began = time.monotonic()
        try:
            message = await self.connect().messages.create(
                model=model,
                max_tokens=MOST_TOKENS_IN_ONE_ANSWER,
                system=rules,
                messages=[{"role": "user", "content": json.dumps(given, ensure_ascii=False, indent=2)}],
                output_config={"format": {"type": "json_schema", "schema": answer_schema}},
            )
        except anthropic.APITimeoutError:
            log.info("%s on %s: no answer within %.0f seconds", role, model, self.time_limit_seconds)
            return ClaudeReply(NOT_REACHED, detail="The Claude API did not answer within the time limit.")
        except anthropic.APIConnectionError as error:
            log.info("%s on %s: no connection: %s", role, model, error)
            return ClaudeReply(NOT_REACHED, detail="There is no connection to the Claude API.")
        except anthropic.APIStatusError as error:
            log.info("%s on %s: error %s: %s", role, model, error.status_code, error.message)
            return ClaudeReply(NOT_REACHED, detail=f"The Claude API sent the error {error.status_code}: {error.message}")
        outcome = outcome_of(message.stop_reason)
        log.info(
            "%s on %s: %s tokens in, %s tokens out, %.1f seconds, %s",
            role,
            model,
            message.usage.input_tokens,
            message.usage.output_tokens,
            time.monotonic() - began,
            outcome,
        )
        text = next((block.text for block in message.content if block.type == "text"), "")
        return ClaudeReply(outcome, text=text, detail=f"The call ended with {message.stop_reason}.")
