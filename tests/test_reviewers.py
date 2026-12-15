import pytest

from service_builder import claude_api_client, reviewers
from service_builder.claude_api_client import ClaudeReply, Limits
from service_builder.reviewers import Reviewers
from tests.stand_ins import review, reviewed

pytestmark = pytest.mark.anyio

STANDARD = "Different wording is accepted. Every fact must be there."
RESPONSE_SCHEMA = {"type": "object", "properties": {"summary": {"type": "string"}, "urgent": {"type": "boolean"}}}
BATCH = [
    {
        "challenge": 3,
        "input": {"body": "Billed twice."},
        "expected_output": {"summary": "The customer was billed twice.", "urgent": False},
        "worker_result": {"summary": "Double billing.", "urgent": False},
        "fields_that_differ": ["summary"],
    },
    {
        "challenge": 8,
        "input": {"body": "Locked out."},
        "expected_output": {"summary": "The customer is locked out.", "urgent": True},
        "worker_result": {"summary": "Cannot log in.", "urgent": False},
        "fields_that_differ": ["summary", "urgent"],
    },
]
GOOD = [review(3, "pass", []), review(8, "fail", ["urgent"])]
LIMITS = Limits(seconds=110.0, tokens=16000)


async def judge(claude):
    return await Reviewers(claude, "the-reviewer-model", 300, LIMITS).review(STANDARD, RESPONSE_SCHEMA, BATCH)


async def test_a_reviewer_is_given_the_standard_the_response_fields_and_the_batch_and_nothing_else(claude):
    claude.will_reply(reviewed(GOOD))

    outcome = await judge(claude)

    asked = claude.asked[0]
    assert asked["role"] == "reviewer"
    assert asked["model"] == "the-reviewer-model"
    assert asked["given"] == {"review_standard": STANDARD, "response_fields": RESPONSE_SCHEMA, "challenges": BATCH}
    assert outcome.kind == reviewers.JUDGED
    assert outcome.reviews[3]["verdict"] == "pass"
    assert outcome.reviews[8] == {
        "verdict": "fail",
        "explanation": "Explanation for challenge 8.",
        "failed_fields": ["urgent"],
        "standard_gap": None,
    }
    assert len(claude.asked) == 1


async def test_the_verdict_is_read_without_regard_to_capital_letters(claude):
    claude.will_reply(reviewed([review(3, "PASS", []), review(8, "Fail", ["urgent"])]))
    outcome = await judge(claude)
    assert [outcome.reviews[3]["verdict"], outcome.reviews[8]["verdict"]] == ["pass", "fail"]


async def test_an_explanation_is_cut_at_the_longest_length(claude):
    long = review(3, "pass", [])
    long["explanation"] = "x" * 400
    claude.will_reply(reviewed([long, review(8, "fail", ["urgent"])]))
    outcome = await judge(claude)
    assert len(outcome.reviews[3]["explanation"]) == 300


async def test_a_gap_in_the_standard_is_kept(claude):
    claude.will_reply(reviewed([review(3, "pass", [], "The standard does not say if short forms count."), review(8, "fail", ["urgent"])]))
    outcome = await judge(claude)
    assert outcome.reviews[3]["standard_gap"] == "The standard does not say if short forms count."


def no_explanation(entry: dict) -> dict:
    return {**entry, "explanation": "  "}


ANSWERS_THAT_FAIL_A_CHECK = [
    ClaudeReply(claude_api_client.CUT_OFF, text='{"reviews": ['),
    ClaudeReply(claude_api_client.REFUSED),
    reviewed([review(3, "pass", [])]),
    reviewed(GOOD + [review(9, "pass", [])]),
    reviewed([review(3, "pass", []), review(3, "pass", [])]),
    reviewed([review(3, "maybe", []), review(8, "fail", ["urgent"])]),
    reviewed([review(3, "pass", ["summary"]), review(8, "fail", ["urgent"])]),
    reviewed([review(3, "pass", []), review(8, "fail", [])]),
    reviewed([review(3, "fail", ["urgent"]), review(8, "fail", ["urgent"])]),
    reviewed([no_explanation(review(3, "pass", [])), review(8, "fail", ["urgent"])]),
    ClaudeReply(claude_api_client.ENDED_NORMALLY, text="not json"),
]


@pytest.mark.parametrize("bad", ANSWERS_THAT_FAIL_A_CHECK)
async def test_an_answer_that_fails_a_check_sends_the_batch_once_more(claude, bad):
    claude.will_reply(bad)
    claude.will_reply(reviewed(GOOD))

    outcome = await judge(claude)

    assert outcome.kind == reviewers.JUDGED
    assert len(claude.asked) == 2
    assert claude.asked[0] == claude.asked[1]


@pytest.mark.parametrize("bad", ANSWERS_THAT_FAIL_A_CHECK)
async def test_two_answers_that_fail_a_check_mean_the_review_could_not_be_completed(claude, bad):
    claude.will_reply(bad)
    claude.will_reply(bad)

    outcome = await judge(claude)

    assert outcome.kind == reviewers.COULD_NOT_BE_COMPLETED
    assert outcome.reviews == {}
    assert len(claude.asked) == 2


async def test_a_reviewer_that_is_reached_on_the_second_try_judges(claude):
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="No connection."))
    claude.will_reply(reviewed(GOOD))
    assert (await judge(claude)).kind == reviewers.JUDGED


async def test_a_reviewer_that_cannot_be_reached_on_the_second_try_is_not_reached(claude):
    claude.will_reply(reviewed([review(3, "pass", [])]))
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."))

    outcome = await judge(claude)

    assert outcome.kind == reviewers.NOT_REACHED
    assert outcome.detail == "There is no connection to the Claude API."


async def test_the_standard_and_the_fields_come_again_in_later_calls_and_the_batch_does_not(claude):
    claude.will_reply(reviewed(GOOD))

    await judge(claude)

    assert claude.asked[0]["again_in_later_calls"] == [{"review_standard": STANDARD, "response_fields": RESPONSE_SCHEMA}]
    assert claude.asked[0]["in_this_call_only"] == {"challenges": BATCH}
