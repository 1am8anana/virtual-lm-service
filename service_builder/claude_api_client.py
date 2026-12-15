import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field

import anthropic

log = logging.getLogger("service_builder.claude_api_client")

ENDED_NORMALLY = "ended_normally"
NOT_REACHED = "not_reached"
CUT_OFF = "cut_off"
REFUSED = "refused"

KEPT_FOR_AN_HOUR = {"type": "ephemeral", "ttl": "1h"}


@dataclass(frozen=True)
class Limits:
    seconds: float
    tokens: int


@dataclass(frozen=True)
class Given:
    again_in_later_calls: list[dict] = field(default_factory=list)
    in_this_call_only: dict | None = None


@dataclass(frozen=True)
class ClaudeReply:
    outcome: str
    text: str = ""
    detail: str = ""


def as_block(part: dict) -> dict:
    return {"type": "text", "text": json.dumps(part, ensure_ascii=False, indent=2)}


def as_blocks(given: Given) -> list[dict]:
    blocks = [as_block(part) for part in given.again_in_later_calls]
    for block in blocks[:1] + blocks[-1:]:
        block["cache_control"] = KEPT_FOR_AN_HOUR
    if given.in_this_call_only is not None:
        blocks.append(as_block(given.in_this_call_only))
    return blocks


def outcome_of(stop_reason: str | None) -> str:
    if stop_reason == "end_turn":
        return ENDED_NORMALLY
    if stop_reason == "refusal":
        return REFUSED
    return CUT_OFF


class ClaudeApiClient:
    def __init__(self, client: object = None):
        self.client = client

    def connect(self) -> object:
        if self.client is None:
            self.client = anthropic.AsyncAnthropic(max_retries=0)
        return self.client

    async def ask(
        self, role: str, model: str, rules: str, given: Given, answer_schema: dict, limits: Limits
    ) -> ClaudeReply:
        if self.client is None and not os.environ.get("ANTHROPIC_API_KEY"):
            return ClaudeReply(NOT_REACHED, detail="The Claude API key is not set on the server.")
        began = time.monotonic()
        try:
            async with asyncio.timeout(limits.seconds):
                async with self.connect().messages.stream(
                    model=model,
                    max_tokens=limits.tokens,
                    system=rules,
                    messages=[{"role": "user", "content": as_blocks(given)}],
                    output_config={"format": {"type": "json_schema", "schema": answer_schema}},
                ) as stream:
                    message = await stream.get_final_message()
        except (TimeoutError, anthropic.APITimeoutError):
            log.info("%s on %s: no answer within %.0f seconds", role, model, limits.seconds)
            return ClaudeReply(NOT_REACHED, detail="The Claude API did not answer within the time limit.")
        except anthropic.APIConnectionError as error:
            log.info("%s on %s: no connection: %s", role, model, error)
            return ClaudeReply(NOT_REACHED, detail="There is no connection to the Claude API.")
        except anthropic.APIStatusError as error:
            log.info("%s on %s: error %s: %s", role, model, error.status_code, error.message)
            return ClaudeReply(NOT_REACHED, detail=f"The Claude API sent the error {error.status_code}: {error.message}")
        outcome = outcome_of(message.stop_reason)
        log.info(
            "%s on %s: %s tokens in, %s more written to the cache, %s more read from the cache, "
            "%s tokens out, %.1f seconds, %s",
            role,
            model,
            message.usage.input_tokens,
            message.usage.cache_creation_input_tokens or 0,
            message.usage.cache_read_input_tokens or 0,
            message.usage.output_tokens,
            time.monotonic() - began,
            outcome,
        )
        text = next((block.text for block in message.content if block.type == "text"), "")
        return ClaudeReply(outcome, text=text, detail=f"The call ended with {message.stop_reason}.")
