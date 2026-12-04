import json
from dataclasses import dataclass

from service_builder import claude_api_client
from service_builder.claude_api_client import ClaudeApiClient, ClaudeReply

ROLE = "trainer"

RULES_FOR_A_REVIEW_STANDARD = """You write the review standard of a virtual API service.

A virtual service answers one request with one response. Its answers come from a small language model that follows an instruction. The service is tested on challenges: each challenge has an input and an expected output. When an answer does not equal the expected output exactly, reviewers judge it against the review standard, and nothing else.

Write the review standard: a description of which differences from the expected output are acceptable, and which are not.

- Go through every field of the response and say how it is judged.
- For a field with fixed choices, a yes or no, or a number, say whether only the exact value is acceptable.
- For a field of free text, say what must be the same as expected, such as the facts and the meaning, and what may differ, such as the wording, the length or the order.
- Base the standard on the description, the fields, the challenges and the knowledge you are given. Do not add demands that they do not support.
- Write for a reviewer who sees only the standard, the response fields, and one challenge with its result. Be specific enough that two reviewers reach the same verdict.
- Use plain sentences or a short list, in 300 words at most."""

REVIEW_STANDARD_SCHEMA = {
    "type": "object",
    "properties": {
        "review_standard": {
            "type": "string",
            "description": "The review standard, as plain text.",
        }
    },
    "required": ["review_standard"],
    "additionalProperties": False,
}

CHALLENGE_FIELDS = ("number", "input", "expected_output")


@dataclass(frozen=True)
class TrainerAnswer:
    text: str | None = None
    went_wrong: str = ""


def usable_text(reply: ClaudeReply, field: str) -> str | None:
    if reply.outcome != claude_api_client.ENDED_NORMALLY:
        return None
    try:
        text = json.loads(reply.text)[field]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(text, str) or text.strip() == "":
        return None
    return text.strip()


def what_went_wrong(reply: ClaudeReply) -> str:
    if reply.outcome == claude_api_client.NOT_REACHED:
        return reply.detail
    if reply.outcome == claude_api_client.CUT_OFF:
        return "The trainer's answer was cut off before it was complete."
    if reply.outcome == claude_api_client.REFUSED:
        return "The trainer declined to answer."
    return "The trainer's answer was empty."


def what_the_service_is(service: dict, challenges: list[dict], knowledge: str | None) -> dict:
    return {
        "name": service["name"],
        "description": service["description"],
        "request_schema": service["request_schema"],
        "response_schema": service["response_schema"],
        "challenges": [{field: challenge[field] for field in CHALLENGE_FIELDS} for challenge in challenges],
        "knowledge": knowledge or "",
    }


class Trainer:
    def __init__(self, claude: ClaudeApiClient, model: str):
        self.claude = claude
        self.model = model

    async def write_review_standard(
        self,
        service: dict,
        challenges: list[dict],
        knowledge: str | None,
    ) -> TrainerAnswer:
        given = what_the_service_is(service, challenges, knowledge)
        return await self.ask_twice(RULES_FOR_A_REVIEW_STANDARD, given, REVIEW_STANDARD_SCHEMA, "review_standard")

    async def ask_twice(self, rules: str, given: dict, answer_schema: dict, field: str) -> TrainerAnswer:
        reply = await self.claude.ask(ROLE, self.model, rules, given, answer_schema)
        text = usable_text(reply, field)
        if text is None:
            reply = await self.claude.ask(ROLE, self.model, rules, given, answer_schema)
            text = usable_text(reply, field)
        if text is None:
            return TrainerAnswer(went_wrong=what_went_wrong(reply))
        return TrainerAnswer(text=text)
