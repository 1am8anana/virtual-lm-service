import pytest

from service_builder import claude_api_client
from service_builder.claude_api_client import ClaudeReply, Limits
from service_builder.trainer import Trainer
from tests.conftest import DRAFT
from tests.stand_ins import diagnosed, wrote

pytestmark = pytest.mark.anyio

CHALLENGES = [
    {"id": 7, "number": 1, "input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "c"}},
]
STANDARD = "The summary must hold every fact of the expected summary."
LIMITS = Limits(seconds=110.0, tokens=16000)
LIMITS_IN_A_RUN = Limits(seconds=600.0, tokens=64000)


@pytest.fixture
def service(store) -> dict:
    store.write_instruction(DRAFT, "A secret instruction.", "user")
    return store.read_service(DRAFT)


def a_trainer(claude) -> Trainer:
    return Trainer(claude, "the-trainer-model", LIMITS, LIMITS_IN_A_RUN)


async def write(claude, service, knowledge="Tickets come from the helpdesk."):
    return await a_trainer(claude).write_review_standard(service, CHALLENGES, knowledge)


async def test_the_trainer_is_given_the_description_the_spec_the_challenges_and_the_knowledge(claude, service):
    claude.will_reply(wrote("review_standard", STANDARD))

    answer = await write(claude, service)

    asked = claude.asked[0]
    assert asked["role"] == "trainer"
    assert asked["model"] == "the-trainer-model"
    assert asked["given"] == {
        "name": DRAFT,
        "description": service["description"],
        "request_schema": service["request_schema"],
        "response_schema": service["response_schema"],
        "challenges": [{"number": 1, "input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "c"}}],
        "knowledge": "Tickets come from the helpdesk.",
    }
    assert answer.value == STANDARD


async def test_a_usable_answer_on_the_first_try_costs_one_call(claude, service):
    claude.will_reply(wrote("review_standard", STANDARD))
    await write(claude, service)
    assert len(claude.asked) == 1


@pytest.mark.parametrize(
    "unusable",
    [
        ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."),
        ClaudeReply(claude_api_client.CUT_OFF, text='{"review_standard": "The summ'),
        ClaudeReply(claude_api_client.REFUSED),
        wrote("review_standard", "   "),
        ClaudeReply(claude_api_client.ENDED_NORMALLY, text="not json"),
    ],
)
async def test_an_unusable_answer_is_asked_for_once_more_with_the_same_call(claude, service, unusable):
    claude.will_reply(unusable)
    claude.will_reply(wrote("review_standard", STANDARD))

    answer = await write(claude, service)

    assert answer.value == STANDARD
    assert len(claude.asked) == 2
    assert claude.asked[0] == claude.asked[1]


@pytest.mark.parametrize(
    "unusable, went_wrong",
    [
        (
            ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."),
            "There is no connection to the Claude API.",
        ),
        (ClaudeReply(claude_api_client.CUT_OFF), "The trainer's answer was cut off before it was complete."),
        (ClaudeReply(claude_api_client.REFUSED), "The trainer declined to answer."),
        (wrote("review_standard", ""), "The trainer's answer was empty."),
    ],
)
async def test_two_unusable_answers_give_up_and_say_what_went_wrong(claude, service, unusable, went_wrong):
    claude.will_reply(unusable)
    claude.will_reply(unusable)

    answer = await write(claude, service)

    assert answer.value is None
    assert answer.went_wrong == went_wrong
    assert len(claude.asked) == 2


async def test_a_review_standard_is_written_inside_the_limits_of_a_tool_call(claude, service):
    claude.will_reply(wrote("review_standard", STANDARD))

    await write(claude, service)

    assert claude.asked[0]["limits"] == LIMITS


async def test_an_instruction_and_a_diagnosis_are_written_inside_the_larger_limits_of_a_run(claude, service):
    record = {"baseline": None, "rounds": []}
    claude.will_reply(wrote("instruction", "Summarise the ticket."))
    claude.will_reply(diagnosed())

    await a_trainer(claude).write_instruction(service, CHALLENGES, None, STANDARD, record)
    await a_trainer(claude).diagnose(service, CHALLENGES, None, STANDARD, record, "Summarise the ticket.", {})

    assert [asked["limits"] for asked in claude.asked] == [LIMITS_IN_A_RUN, LIMITS_IN_A_RUN]


async def test_a_review_standard_is_asked_for_in_one_part_that_no_later_call_sends_again(claude, service):
    claude.will_reply(wrote("review_standard", STANDARD))

    await write(claude, service)

    assert claude.asked[0]["again_in_later_calls"] == []
    assert claude.asked[0]["in_this_call_only"]["name"] == DRAFT


async def test_in_a_run_the_service_the_baseline_and_each_earlier_round_are_parts_that_come_again(claude, service):
    round_1 = {"number": 1, "instruction": "Round 1.", "passed": 0, "total": 1, "diagnosis": {}}
    record = {"baseline": {"instruction": "Start.", "passed": 0, "total": 1, "digest": {}}, "rounds": [round_1]}
    claude.will_reply(wrote("instruction", "Round 2."))
    claude.will_reply(diagnosed())

    await a_trainer(claude).write_instruction(service, CHALLENGES, None, STANDARD, record)
    await a_trainer(claude).diagnose(service, CHALLENGES, None, STANDARD, record, "Round 2.", {"passed": 1})

    for_the_instruction, for_the_diagnosis = claude.asked
    the_service, the_baseline, the_round = for_the_instruction["again_in_later_calls"]
    assert the_service["challenges"] == [{"number": 1, "input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "c"}}]
    assert the_service["review_standard"] == STANDARD
    assert the_baseline == {"baseline": record["baseline"]}
    assert the_round == {"round_1": round_1}
    assert for_the_instruction["in_this_call_only"] is None
    assert for_the_diagnosis["again_in_later_calls"] == for_the_instruction["again_in_later_calls"]
    assert for_the_diagnosis["in_this_call_only"] == {
        "instruction_of_this_round": "Round 2.",
        "digest_of_this_round": {"passed": 1},
    }
