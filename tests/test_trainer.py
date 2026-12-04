import pytest

from service_builder import claude_api_client
from service_builder.claude_api_client import ClaudeReply
from service_builder.trainer import Trainer
from tests.conftest import DRAFT
from tests.stand_ins import wrote

pytestmark = pytest.mark.anyio

CHALLENGES = [
    {"id": 7, "number": 1, "input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "c"}},
]
STANDARD = "The summary must hold every fact of the expected summary."


@pytest.fixture
def service(store) -> dict:
    store.write_instruction(DRAFT, "A secret instruction.", "user")
    return store.read_service(DRAFT)


async def write(claude, service, knowledge="Tickets come from the helpdesk."):
    return await Trainer(claude, "the-trainer-model").write_review_standard(service, CHALLENGES, knowledge)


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
