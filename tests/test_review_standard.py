import pytest

from service_builder import claude_api_client
from service_builder.claude_api_client import ClaudeReply
from service_builder.failure import Failure
from service_builder.refusal import RUN_IS_GOING, SERVICE_LACKS_SOMETHING, STATUS_DOES_NOT_ALLOW
from tests.conftest import DRAFT, RELEASED, RETIRED, start_steering_run, start_validation_report
from tests.stand_ins import wrote

pytestmark = pytest.mark.anyio

OWN = "Different wording is accepted. Every fact of the expected summary must be there."
BY_THE_TRAINER = "Judge the summary by its facts, not by its wording."
ROWS = [{"input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "c"}}]


async def test_flow_i1_the_users_own_standard_is_saved_as_written(operations, claude):
    saved = await operations.write_review_standard(DRAFT, OWN, None)

    assert saved == {"name": DRAFT, "review_standard": OWN, "review_standard_written_by": "chat_side"}
    assert operations.read_review_standard(DRAFT) == saved
    assert claude.asked == []


async def test_a_service_with_no_standard_reads_as_none(operations):
    assert operations.read_review_standard(DRAFT) == {
        "name": DRAFT,
        "review_standard": None,
        "review_standard_written_by": None,
    }


async def test_flow_i1_the_trainer_writes_the_standard_when_no_text_is_given(operations, claude):
    operations.import_challenges(DRAFT, ROWS)
    claude.will_reply(wrote("review_standard", BY_THE_TRAINER))

    saved = await operations.write_review_standard(DRAFT, None, "Summaries are read by agents in a hurry.")

    assert saved == {"name": DRAFT, "review_standard": BY_THE_TRAINER, "review_standard_written_by": "trainer"}
    assert claude.asked[0]["given"]["knowledge"] == "Summaries are read by agents in a hurry."
    assert claude.asked[0]["given"]["challenges"][0]["expected_output"] == {"summary": "c"}


async def test_the_knowledge_is_used_for_that_one_call_and_is_not_kept(operations, claude, store):
    operations.import_challenges(DRAFT, ROWS)
    claude.will_reply(wrote("review_standard", BY_THE_TRAINER))

    await operations.write_review_standard(DRAFT, None, "A secret piece of knowledge.")

    assert "A secret piece of knowledge." not in "\n".join(store.db.iterdump())


async def test_the_trainer_needs_challenges_and_the_users_own_text_does_not(operations, claude):
    refusal = await operations.write_review_standard(DRAFT, None, None)
    assert refusal.check == SERVICE_LACKS_SOMETHING
    assert "`import-challenges`" in refusal.next_step
    assert claude.asked == []

    assert (await operations.write_review_standard(DRAFT, OWN, None))["review_standard"] == OWN


async def test_a_trainer_that_fails_twice_saves_nothing_and_the_earlier_standard_stays(operations, claude):
    operations.import_challenges(DRAFT, ROWS)
    await operations.write_review_standard(DRAFT, OWN, None)
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."))
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."))

    outcome = await operations.write_review_standard(DRAFT, None, None)

    assert isinstance(outcome, Failure)
    assert outcome.failure == "trainer_failed"
    assert outcome.why == "There is no connection to the Claude API."
    assert "Nothing was saved." in outcome.next_step
    assert operations.read_review_standard(DRAFT)["review_standard"] == OWN
    assert len(claude.asked) == 2


async def test_the_checks_are_made_again_before_the_trainers_standard_is_saved(operations, claude):
    operations.import_challenges(DRAFT, ROWS)
    claude.will_reply(wrote("review_standard", BY_THE_TRAINER))
    claude.before_it_answers = lambda: operations.release(DRAFT)

    refusal = await operations.write_review_standard(DRAFT, None, None)

    assert refusal.check == STATUS_DOES_NOT_ALLOW
    assert operations.read_review_standard(DRAFT)["review_standard"] is None


async def test_a_new_standard_takes_the_place_of_the_earlier_one_and_removes_nothing(operations, store):
    operations.import_challenges(DRAFT, ROWS)
    start_validation_report(store, DRAFT, "finished")
    await operations.write_review_standard(DRAFT, "First.", None)

    await operations.write_review_standard(DRAFT, "Second.", None)

    assert operations.read_review_standard(DRAFT)["review_standard"] == "Second."
    assert operations.read_validation_report(DRAFT)["state"] == "finished"
    assert len(operations.read_challenges(DRAFT)["challenges"]) == 1


async def test_the_standard_is_kept_when_challenges_are_imported_again(operations):
    await operations.write_review_standard(DRAFT, OWN, None)
    operations.import_challenges(DRAFT, ROWS)
    assert operations.read_review_standard(DRAFT)["review_standard"] == OWN


@pytest.mark.parametrize("name", [RELEASED, RETIRED])
async def test_only_a_draft_takes_a_standard(operations, name):
    assert (await operations.write_review_standard(name, OWN, None)).check == STATUS_DOES_NOT_ALLOW


async def test_no_new_standard_while_a_run_is_going(operations, store):
    start_steering_run(store, DRAFT, "running")
    assert (await operations.write_review_standard(DRAFT, OWN, None)).check == RUN_IS_GOING


@pytest.mark.parametrize("name", [DRAFT, RELEASED, RETIRED])
def test_the_standard_is_read_in_every_status(operations, name):
    assert operations.read_review_standard(name)["name"] == name
