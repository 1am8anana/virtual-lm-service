import json
from dataclasses import dataclass

from service_builder import claude_api_client, schemas
from service_builder.claude_api_client import ClaudeApiClient, ClaudeReply, Given, Limits

ROLE = "trainer"

WHAT_A_SERVICE_IS = """A virtual service answers one request with one response. Its answers come from a small language model, the worker, that follows an instruction. The service is tested on challenges: each challenge has an input and an expected output."""

WHAT_A_RUN_GIVES = """What you are given comes as several JSON objects, one after another: the service with its challenges, then the baseline, then one object for each earlier round."""

RULES_FOR_A_REVIEW_STANDARD = f"""You write the review standard of a virtual API service.

{WHAT_A_SERVICE_IS} When an answer does not equal the expected output exactly, reviewers judge it against the review standard, and nothing else.

Write the review standard: a description of which differences from the expected output are acceptable, and which are not.

- Go through every field of the response and say how it is judged.
- For a field with fixed choices, a yes or no, or a number, say whether only the exact value is acceptable.
- For a field of free text, say what must be the same as expected, such as the facts and the meaning, and what may differ, such as the wording, the length or the order.
- Base the standard on the description, the fields, the challenges and the knowledge you are given. Do not add demands that they do not support.
- Write for a reviewer who sees only the standard, the response fields, and one challenge with its result. Be specific enough that two reviewers reach the same verdict.
- Use plain sentences or a short list, in 300 words at most."""

RULES_FOR_AN_INSTRUCTION = f"""You write the instruction of a virtual API service.

{WHAT_A_SERVICE_IS}

The worker is given two things only: your instruction, and one request. It is not shown the response fields, the challenges, the knowledge or the review standard. The response fields only limit what it can write. So the instruction must say everything the worker needs to know.

{WHAT_A_RUN_GIVES}

Write the instruction that makes the worker give the expected output for every challenge.

- Say what the task is, what each field of the response means, and which values it can take.
- Give the rules that decide between the values. Draw them from the challenges and from the knowledge.
- Write rules that hold for requests like these, not only for these. Do not list the challenges or their expected outputs in the instruction.
- The worker is small. Use short, plain sentences and a clear order.
- When a review standard is given, a result is judged against it, so aim at what the standard asks for.
- You are given the record of the earlier rounds: each instruction, how many challenges it passed, and what was found. Build on what worked, change what the last diagnosis found, and do not repeat an instruction that was tried.

Reply with the full text of the new instruction."""

RULES_FOR_A_DIAGNOSIS = f"""You diagnose one round of prompt-steering for a virtual API service.

{WHAT_A_SERVICE_IS}

The worker is given two things only: the instruction, and one request. You are given the instruction of this round and the digest of its validation: how many challenges passed, and for each failed challenge why it failed and in which fields.

{WHAT_A_RUN_GIVES} The instruction and the digest of this round come last.

Say why the worker passed or failed, challenge by challenge, so that the next instruction can be better.

- Give one finding for each challenge: what in the instruction led to the result. For a failed challenge, name the rule that is missing, unclear or wrong.
- Then say in one or two sentences what to change in the next instruction.
- Be specific and short."""

REVIEW_STANDARD_SCHEMA = {
    "type": "object",
    "properties": {
        "review_standard": {"type": "string", "description": "The review standard, as plain text."},
    },
    "required": ["review_standard"],
    "additionalProperties": False,
}

INSTRUCTION_SCHEMA = {
    "type": "object",
    "properties": {
        "instruction": {"type": "string", "description": "The full text of the instruction for the worker."},
    },
    "required": ["instruction"],
    "additionalProperties": False,
}

DIAGNOSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "One or two sentences on how the round went."},
        "findings": {
            "type": "array",
            "description": "One entry for each challenge.",
            "items": {
                "type": "object",
                "properties": {
                    "challenge": {"type": "integer", "description": "The number of the challenge."},
                    "finding": {"type": "string", "description": "Why the worker passed or failed it."},
                },
                "required": ["challenge", "finding"],
                "additionalProperties": False,
            },
        },
        "planned_change": {"type": "string", "description": "What to change in the next instruction."},
    },
    "required": ["summary", "findings", "planned_change"],
    "additionalProperties": False,
}

CHALLENGE_FIELDS = ("number", "input", "expected_output")


@dataclass(frozen=True)
class TrainerAnswer:
    value: object = None
    went_wrong: str = ""


def usable(reply: ClaudeReply, answer_schema: dict) -> dict | None:
    if reply.outcome != claude_api_client.ENDED_NORMALLY:
        return None
    try:
        answer = json.loads(reply.text)
    except ValueError:
        return None
    if schemas.problems(answer, answer_schema):
        return None
    texts = [value for value in answer.values() if isinstance(value, str)]
    if any(text.strip() == "" for text in texts):
        return None
    return answer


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


def what_a_run_has(
    service: dict, challenges: list[dict], knowledge: str | None, review_standard: str | None, record: dict
) -> list[dict]:
    the_service = what_the_service_is(service, challenges, knowledge)
    the_service["review_standard"] = review_standard or ""
    earlier_rounds = [{f"round_{one['number']}": one} for one in record["rounds"]]
    return [the_service, {"baseline": record["baseline"]}, *earlier_rounds]


class Trainer:
    def __init__(self, claude: ClaudeApiClient, model: str, limits: Limits, limits_in_a_run: Limits):
        self.claude = claude
        self.model = model
        self.limits = limits
        self.limits_in_a_run = limits_in_a_run

    async def write_review_standard(
        self,
        service: dict,
        challenges: list[dict],
        knowledge: str | None,
    ) -> TrainerAnswer:
        given = Given(in_this_call_only=what_the_service_is(service, challenges, knowledge))
        answer = await self.ask_twice(RULES_FOR_A_REVIEW_STANDARD, given, REVIEW_STANDARD_SCHEMA, self.limits)
        if answer.value is None:
            return answer
        return TrainerAnswer(value=answer.value["review_standard"].strip())

    async def write_instruction(
        self,
        service: dict,
        challenges: list[dict],
        knowledge: str | None,
        review_standard: str | None,
        record: dict,
    ) -> TrainerAnswer:
        given = Given(what_a_run_has(service, challenges, knowledge, review_standard, record))
        answer = await self.ask_twice(RULES_FOR_AN_INSTRUCTION, given, INSTRUCTION_SCHEMA, self.limits_in_a_run)
        if answer.value is None:
            return answer
        return TrainerAnswer(value=answer.value["instruction"].strip())

    async def diagnose(
        self,
        service: dict,
        challenges: list[dict],
        knowledge: str | None,
        review_standard: str | None,
        record: dict,
        instruction: str,
        digest: dict,
    ) -> TrainerAnswer:
        given = Given(
            what_a_run_has(service, challenges, knowledge, review_standard, record),
            {"instruction_of_this_round": instruction, "digest_of_this_round": digest},
        )
        return await self.ask_twice(RULES_FOR_A_DIAGNOSIS, given, DIAGNOSIS_SCHEMA, self.limits_in_a_run)

    async def ask_twice(self, rules: str, given: Given, answer_schema: dict, limits: Limits) -> TrainerAnswer:
        reply = await self.claude.ask(ROLE, self.model, rules, given, answer_schema, limits)
        answer = usable(reply, answer_schema)
        if answer is None:
            reply = await self.claude.ask(ROLE, self.model, rules, given, answer_schema, limits)
            answer = usable(reply, answer_schema)
        if answer is None:
            return TrainerAnswer(went_wrong=what_went_wrong(reply))
        return TrainerAnswer(value=answer)
