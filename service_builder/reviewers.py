import json
from dataclasses import dataclass, field
from pathlib import Path

from service_builder import claude_api_client, schemas
from service_builder.claude_api_client import ClaudeApiClient, ClaudeReply, Given, Limits

ROLE = "reviewer"

RESPONSE_SCHEMA = json.loads((Path(__file__).parent / "reviewer_response.schema.json").read_text())

RULES = """You are a reviewer of a virtual API service.

A virtual service answers one request with one response. You are given the review standard of the service, the fields of its response, and a batch of challenges. Each challenge has its number, the input, the expected output, the result the service gave, and the names of the fields in which the result differs from the expected output.

Decide for each challenge whether the result passes.

- Judge by the review standard only. Be neither stricter nor looser than it.
- Judge only the fields that differ.
- Judge each challenge on its own.
- Where the standard is silent, accept a difference only if the meaning and the facts are the same as expected, and say what was missing in standard_gap.

Give one entry for each challenge of the batch, in the order given."""

JUDGED = "judged"
COULD_NOT_BE_COMPLETED = "could_not_be_completed"
NOT_REACHED = "not_reached"


@dataclass(frozen=True)
class BatchOutcome:
    kind: str
    reviews: dict = field(default_factory=dict)
    detail: str = ""


def read_entries(reply: ClaudeReply) -> list[dict] | None:
    if reply.outcome != claude_api_client.ENDED_NORMALLY:
        return None
    try:
        answer = json.loads(reply.text)
        for entry in answer["reviews"]:
            entry["verdict"] = entry["verdict"].lower()
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    if schemas.problems(answer, RESPONSE_SCHEMA):
        return None
    return answer["reviews"]


def checked(batch: list[dict], reply: ClaudeReply, longest_explanation: int) -> dict | None:
    entries = read_entries(reply)
    if entries is None:
        return None
    asked = sorted(item["challenge"] for item in batch)
    answered = sorted(entry["challenge"] for entry in entries)
    if answered != asked:
        return None
    differ = {item["challenge"]: item["fields_that_differ"] for item in batch}
    reviews = {}
    for entry in entries:
        verdict = entry["verdict"]
        failed_fields = entry["failed_fields"]
        explanation = entry["explanation"].strip()
        if verdict == "pass" and failed_fields:
            return None
        if verdict == "fail" and not failed_fields:
            return None
        if any(name not in differ[entry["challenge"]] for name in failed_fields):
            return None
        if explanation == "":
            return None
        reviews[entry["challenge"]] = {
            "verdict": verdict,
            "explanation": explanation[:longest_explanation],
            "failed_fields": failed_fields,
            "standard_gap": entry["standard_gap"] or None,
        }
    return reviews


class Reviewers:
    def __init__(self, claude: ClaudeApiClient, model: str, longest_explanation: int, limits: Limits):
        self.claude = claude
        self.model = model
        self.longest_explanation = longest_explanation
        self.limits = limits

    async def review(self, review_standard: str, response_schema: dict, batch: list[dict]) -> BatchOutcome:
        given = Given(
            [{"review_standard": review_standard, "response_fields": response_schema}],
            {"challenges": batch},
        )
        reply = await self.claude.ask(ROLE, self.model, RULES, given, RESPONSE_SCHEMA, self.limits)
        reviews = checked(batch, reply, self.longest_explanation)
        if reviews is None:
            reply = await self.claude.ask(ROLE, self.model, RULES, given, RESPONSE_SCHEMA, self.limits)
            reviews = checked(batch, reply, self.longest_explanation)
        if reviews is not None:
            return BatchOutcome(JUDGED, reviews=reviews)
        if reply.outcome == claude_api_client.NOT_REACHED:
            return BatchOutcome(NOT_REACHED, detail=reply.detail)
        return BatchOutcome(COULD_NOT_BE_COMPLETED)
