import asyncio
import json

import pytest

from service_builder import claude_api_client, worker_client
from service_builder.claude_api_client import ClaudeReply
from service_builder.refusal import NO_SUCH_SERVICE, RUN_IS_GOING, SERVICE_LACKS_SOMETHING, STATUS_DOES_NOT_ALLOW
from service_builder.worker_client import WorkerReply
from tests.conftest import DRAFT, RELEASED, build_operations
from tests.stand_ins import StandInClaude, answered, diagnosed, review, reviewed, wrote

pytestmark = pytest.mark.anyio

TRIAGE = "ticket-triage@helpdesk.3.0"
START = "Summarize the ticket."
STANDARD = "Different wording is accepted."


def rows(count: int) -> list[dict]:
    return [
        {
            "input": {"subject": f"Subject {number}", "body": f"Body {number}"},
            "expected_output": {"summary": f"Summary {number}"},
        }
        for number in range(1, count + 1)
    ]


def worker_answers(worker, passes: list[bool]) -> None:
    for number, passed in enumerate(passes, start=1):
        text = f"Summary {number}" if passed else f"Wrong {number}"
        worker.will_reply(answered({"summary": text}))


def a_round(worker, claude, instruction: str, passes: list[bool]) -> None:
    claude.will_reply(wrote("instruction", instruction))
    worker_answers(worker, passes)
    claude.will_reply(diagnosed())


def ready(operations, challenges: int = 3, instruction: str | None = START) -> str:
    if instruction is not None:
        operations.write_instruction(DRAFT, instruction)
    operations.import_challenges(DRAFT, rows(challenges))
    return DRAFT


async def finish(operations) -> None:
    await asyncio.gather(*operations.steering_engine.going.values())


async def until_the_worker_holds(worker) -> None:
    for _ in range(2000):
        if worker.holding:
            return
        await asyncio.sleep(0.001)
    raise AssertionError("the worker was never asked for the answer that is held")


async def steer(operations, name: str, pass_criteria: str = "exact_match", round_limit: int | None = 3, knowledge=None) -> dict:
    operations.steering(name, pass_criteria, round_limit, knowledge)
    await finish(operations)
    return operations.read_steering_report(name, None)


def instruction_of(operations, name: str) -> tuple:
    read = operations.read_instruction(name)
    return read["instruction"], read["instruction_written_by"]


async def test_steering_answers_at_once_with_the_run_and_its_settings(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, True, True])

    started = operations.steering(name, "exact_match", None, "Agents read the summaries.")

    assert started["state"] == "waiting"
    assert started["now"]["phase"] == "waiting"
    assert started["pass_criteria"] == "exact_match"
    assert started["round_limit"] == 3
    assert started["challenges"] == 3
    assert started["knowledge"] == "Agents read the summaries."
    assert worker.asked == []
    await finish(operations)


async def test_flow_a5_a_round_that_passes_every_challenge_ends_the_run(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [True, True, False])
    a_round(worker, claude, "Round 2.", [True, True, True])

    report = await steer(operations, name)

    assert report["state"] == "ended"
    assert report["ending"] == "all_passed"
    assert report["baseline"] == {"passed": 1, "total": 3}
    assert report["rounds"] == [
        {"number": 1, "step": 5, "passed": 2, "total": 3},
        {"number": 2, "step": 5, "passed": 3, "total": 3},
    ]
    assert report["rounds_used"] == 2
    assert report["kept_round"] == 2
    assert report["best_round"] == 2
    assert instruction_of(operations, name) == ("Round 2.", "steering")
    assert len(claude.asked) == 4


async def test_flow_b_at_the_round_limit_the_best_round_is_kept_and_a_tie_keeps_the_earlier_one(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [False, True, False])
    a_round(worker, claude, "Round 2.", [True, True, False])
    a_round(worker, claude, "Round 3.", [True, False, True])

    report = await steer(operations, name)

    assert report["ending"] == "round_limit_reached"
    assert [one["passed"] for one in report["rounds"]] == [1, 2, 2]
    assert report["kept_round"] == 2
    assert instruction_of(operations, name) == ("Round 2.", "steering")


async def test_no_round_better_than_the_baseline_gives_the_draft_its_instruction_back(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, True, False])
    a_round(worker, claude, "Round 1.", [True, True, False])
    a_round(worker, claude, "Round 2.", [True, False, False])

    report = await steer(operations, name, round_limit=2)

    assert report["ending"] == "no_improvement"
    assert report["kept_round"] is None
    assert report["best_round"] is None
    assert instruction_of(operations, name) == (START, "user")


async def test_a_baseline_that_passes_every_challenge_changes_nothing(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, True, True])

    report = await steer(operations, name)

    assert report["ending"] == "nothing_to_do"
    assert report["rounds"] == []
    assert claude.asked == []
    assert instruction_of(operations, name) == (START, "user")


async def test_with_no_instruction_there_is_no_baseline_and_every_round_counts_as_better(operations, worker, claude):
    name = ready(operations, instruction=None)
    a_round(worker, claude, "Round 1.", [False, False, False])

    report = await steer(operations, name, round_limit=1)

    assert report["baseline"] is None
    assert report["ending"] == "round_limit_reached"
    assert report["kept_round"] == 1
    assert instruction_of(operations, name) == ("Round 1.", "steering")
    assert operations.read_steering_report(name, 0)["state"] == "no_baseline"


async def test_a_validation_that_stops_fails_the_run_and_changes_nothing(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    claude.will_reply(wrote("instruction", "Round 1."))
    worker.will_reply(WorkerReply(worker_client.NOT_REACHED, detail="There is no connection to the worker."))

    report = await steer(operations, name)

    assert report["ending"] == "failed"
    assert report["failed_because"] == "The worker could not be reached. There is no connection to the worker."
    assert report["kept_round"] is None
    assert instruction_of(operations, name) == (START, "user")
    assert operations.read_steering_report(name, 1)["instruction"] == "Round 1."


async def test_a_trainer_that_fails_twice_fails_the_run(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    claude.will_reply(ClaudeReply(claude_api_client.REFUSED))
    claude.will_reply(ClaudeReply(claude_api_client.REFUSED))

    report = await steer(operations, name)

    assert report["ending"] == "failed"
    assert report["failed_because"] == "The trainer could not write an instruction in round 1. The trainer declined to answer."
    assert instruction_of(operations, name) == (START, "user")


async def test_a_diagnosis_that_fails_twice_fails_the_run(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    claude.will_reply(wrote("instruction", "Round 1."))
    worker_answers(worker, [True, True, False])
    claude.will_reply(ClaudeReply(claude_api_client.CUT_OFF))
    claude.will_reply(ClaudeReply(claude_api_client.CUT_OFF))

    report = await steer(operations, name)

    assert report["ending"] == "failed"
    assert report["failed_because"].startswith("The trainer could not diagnose round 1.")
    assert instruction_of(operations, name) == (START, "user")


async def test_a_run_with_no_instruction_that_fails_leaves_the_draft_with_none(operations, worker, claude):
    name = ready(operations, instruction=None)
    claude.will_reply(wrote("instruction", "Round 1."))
    worker.will_reply(WorkerReply(worker_client.NOT_REACHED, detail="No connection."))

    await steer(operations, name)

    assert instruction_of(operations, name) == (None, None)


async def test_in_review_mode_the_trainer_first_writes_a_missing_standard_and_it_stays(operations, worker, claude):
    name = ready(operations)
    claude.will_reply(wrote("review_standard", STANDARD))
    worker_answers(worker, [True, True, True])

    report = await steer(operations, name, pass_criteria="review", knowledge="Agents read the summaries.")

    assert report["ending"] == "nothing_to_do"
    assert report["review_standard_used"] == STANDARD
    assert operations.read_review_standard(name) == {
        "name": name,
        "review_standard": STANDARD,
        "review_standard_written_by": "trainer",
    }
    assert claude.asked[0]["given"]["knowledge"] == "Agents read the summaries."


async def test_a_run_uses_the_saved_standard_from_start_to_finish(operations, worker, claude):
    name = ready(operations)
    await operations.write_review_standard(name, STANDARD, None)
    worker_answers(worker, [True, True, True])

    report = await steer(operations, name, pass_criteria="review")

    assert report["review_standard_used"] == STANDARD
    assert claude.asked == []


async def test_a_verdict_is_kept_when_the_answer_has_not_changed(operations, worker, claude):
    name = ready(operations, challenges=2)
    await operations.write_review_standard(name, STANDARD, None)
    worker_answers(worker, [False, False])
    claude.will_reply(reviewed([review(1, "pass", [], "It does not say if short forms count."), review(2, "fail", ["summary"])]))
    claude.will_reply(wrote("instruction", "Round 1."))
    worker.will_reply(answered({"summary": "Wrong 1"}))
    worker.will_reply(answered({"summary": "Another 2"}))
    claude.will_reply(reviewed([review(2, "fail", ["summary"])]))
    claude.will_reply(diagnosed())

    report = await steer(operations, name, pass_criteria="review", round_limit=1)

    review_calls = [asked for asked in claude.asked if asked["role"] == "reviewer"]
    assert [[item["challenge"] for item in asked["given"]["challenges"]] for asked in review_calls] == [[1, 2], [2]]
    first = operations.read_steering_report(name, 1)["results"][0]
    assert first["why"] == "earlier_verdict_kept"
    assert first["passed"] is True
    assert first["review_verdict"] == "pass"
    assert first["review_standard_gap"] == "It does not say if short forms count."
    assert report["challenges_the_standard_did_not_cover"] == 1
    assert report["ending"] == "no_improvement"


async def test_the_trainer_is_given_the_same_items_and_the_record_of_the_earlier_rounds(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [True, True, False])
    a_round(worker, claude, "Round 2.", [True, True, True])

    await steer(operations, name, knowledge="Agents read the summaries.")

    write_1, diagnose_1, write_2, diagnose_2 = [asked["given"] for asked in claude.asked]
    for given in [write_1, diagnose_1, write_2, diagnose_2]:
        assert given["name"] == name
        assert given["knowledge"] == "Agents read the summaries."
        assert len(given["challenges"]) == 3
        assert "response_schema" in given
    assert write_1["baseline"]["instruction"] == START
    assert write_1["baseline"]["passed"] == 1
    assert write_1["baseline"]["digest"]["failed"] == 2
    assert "round_1" not in write_1
    assert diagnose_1["instruction_of_this_round"] == "Round 1."
    assert diagnose_1["digest_of_this_round"]["passed"] == 2
    earlier = write_2["round_1"]
    assert (earlier["number"], earlier["instruction"], earlier["passed"]) == (1, "Round 1.", 2)
    assert earlier["diagnosis"]["planned_change"] == "Add the missing rule."
    assert "digest" not in earlier


async def test_each_call_of_the_trainer_begins_with_exactly_what_the_call_before_sent_again(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [True, True, False])
    a_round(worker, claude, "Round 2.", [True, True, False])
    a_round(worker, claude, "Round 3.", [True, True, True])

    await steer(operations, name)

    sent_again = [json.dumps(asked["again_in_later_calls"]) for asked in claude.asked]
    write_1, diagnose_1, write_2, diagnose_2, write_3, diagnose_3 = sent_again
    assert diagnose_1 == write_1
    assert diagnose_2 == write_2
    assert diagnose_3 == write_3
    assert write_2.startswith(write_1[:-1])
    assert write_3.startswith(write_2[:-1])
    assert [len(asked["again_in_later_calls"]) for asked in claude.asked] == [2, 2, 3, 3, 4, 4]


async def test_during_a_round_the_draft_answers_with_that_rounds_instruction(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [True, True, True])
    worker.hold_after(3)
    operations.steering(name, "exact_match", 3, None)
    await until_the_worker_holds(worker)

    now = operations.read_steering_report(name, None)["now"]
    assert (now["phase"], now["round"], now["step"]) == ("in_a_round", 1, 3)
    assert instruction_of(operations, name) == ("Round 1.", "steering")

    worker.let_the_answers_go()
    await finish(operations)


async def test_one_steering_run_at_a_time_on_the_whole_server(operations, worker, claude):
    first = ready(operations)
    operations.write_instruction(TRIAGE, "Classify.")
    operations.import_challenges(
        TRIAGE,
        [
            {
                "input": {"subject": "a", "body": "b"},
                "expected_output": {"category": "billing", "priority": "low", "needs_human": False},
            }
        ],
    )
    worker_answers(worker, [True, True, True])
    worker.will_reply(answered({"category": "billing", "priority": "low", "needs_human": False}))
    worker.hold_every_answer()

    operations.steering(first, "exact_match", 3, None)
    operations.steering(TRIAGE, "exact_match", 3, None)
    await until_the_worker_holds(worker)

    assert operations.read_steering_report(first, None)["state"] == "running"
    assert operations.read_steering_report(first, None)["now"]["phase"] == "checking_the_current_instruction"
    assert operations.read_steering_report(TRIAGE, None)["state"] == "waiting"
    assert operations.write_instruction(TRIAGE, "Another.").check == RUN_IS_GOING

    worker.let_the_answers_go()
    await finish(operations)

    assert operations.read_steering_report(first, None)["ending"] == "nothing_to_do"
    assert operations.read_steering_report(TRIAGE, None)["ending"] == "nothing_to_do"


async def test_while_a_run_goes_the_service_takes_no_other_run(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, True, True])
    worker.hold_every_answer()
    operations.steering(name, "exact_match", 3, None)

    assert operations.steering(name, "exact_match", 3, None).check == RUN_IS_GOING
    assert (await operations.validate(name, "exact_match")).check == RUN_IS_GOING
    assert operations.delete(name).check == RUN_IS_GOING

    worker.let_the_answers_go()
    await finish(operations)


async def test_steering_needs_challenges_and_a_draft(operations):
    refusal = operations.steering(DRAFT, "exact_match", 3, None)
    assert refusal.check == SERVICE_LACKS_SOMETHING
    assert "`import-challenges`" in refusal.next_step
    assert operations.steering(RELEASED, "exact_match", 3, None).check == STATUS_DOES_NOT_ALLOW


async def test_a_new_run_takes_the_place_of_the_earlier_one(operations, worker, claude, store):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [True, True, True])
    await steer(operations, name)
    worker_answers(worker, [True, True, True])

    report = await steer(operations, name)

    assert report["ending"] == "nothing_to_do"
    assert report["rounds"] == []
    assert store.db.execute("SELECT COUNT(*) FROM steering_run").fetchone()[0] == 1
    assert store.db.execute("SELECT COUNT(*) FROM round").fetchone()[0] == 0


async def test_a_restart_fails_a_run_that_was_going_and_gives_the_draft_its_instruction_back(operations, worker, claude, store):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    claude.will_reply(wrote("instruction", "Round 1."))
    worker_answers(worker, [True, True, True])
    worker.hold_after(3)
    operations.steering(name, "exact_match", 3, None)
    await until_the_worker_holds(worker)
    for task in list(operations.steering_engine.going.values()):
        task.cancel()
    await asyncio.sleep(0.01)
    assert instruction_of(operations, name) == ("Round 1.", "steering")

    assert operations.after_a_restart() == {"steering_runs_cut_off": 1, "validations_cut_off": 1}

    report = operations.read_steering_report(name, None)
    assert report["state"] == "ended"
    assert report["ending"] == "failed"
    assert report["failed_because"] == "The server restarted while the run was going."
    assert instruction_of(operations, name) == (START, "user")
    assert not store.run_going(name)


async def test_the_report_of_a_round_has_its_instruction_its_results_and_its_diagnosis(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [True, True, True])
    await steer(operations, name)

    one = operations.read_steering_report(name, 1)
    baseline = operations.read_steering_report(name, 0)

    assert one["instruction"] == "Round 1."
    assert one["diagnosis"]["summary"] == "Some challenges failed."
    assert one["digest"]["passed"] == 3
    assert [result["passed"] for result in one["results"]] == [True, True, True]
    assert baseline["instruction"] == START
    assert baseline["instruction_written_by"] == "user"
    assert baseline["digest"]["passed"] == 1
    assert operations.read_steering_report(name, 7) == {
        "name": name,
        "run_id": one["run_id"],
        "round": 7,
        "state": "no_such_round",
        "rounds_used": 1,
    }


def test_a_service_that_was_never_steered_says_so(operations):
    assert operations.read_steering_report(DRAFT, None) == {"name": DRAFT, "state": "no_steering_run"}


class ClaudeThatNeverAnswers(StandInClaude):
    def __init__(self):
        super().__init__()
        self.was_asked = asyncio.Event()

    async def ask(self, role, model, rules, given, answer_schema, limits):
        self.was_asked.set()
        await asyncio.Event().wait()


async def test_a_run_that_is_stopped_ends_at_once_and_keeps_the_best_finished_round(operations, worker, claude, store):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Round 1.", [True, True, False])
    claude.will_reply(wrote("instruction", "Round 2."))
    worker_answers(worker, [True, True, True])
    worker.hold_after(6)
    operations.steering(name, "exact_match", 3, None)
    await until_the_worker_holds(worker)
    assert instruction_of(operations, name) == ("Round 2.", "steering")

    report = await operations.stop_steering(name)

    assert report["state"] == "ended"
    assert report["ending"] == "stopped"
    assert report["kept_round"] == 1
    assert [(one["number"], one["passed"]) for one in report["rounds"]] == [(1, 2), (2, None)]
    assert instruction_of(operations, name) == ("Round 1.", "steering")
    assert store.db.execute("SELECT COUNT(*) FROM validation WHERE state = 'running'").fetchone()[0] == 0
    assert store.run_going(name) is False
    assert operations.read_steering_report(name, 1)["instruction"] == "Round 1."


async def test_a_stop_before_a_round_did_better_than_the_baseline_gives_the_draft_its_instruction_back(
    operations, worker, claude
):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    claude.will_reply(wrote("instruction", "Round 1."))
    worker_answers(worker, [True, True, True])
    worker.hold_after(3)
    operations.steering(name, "exact_match", 3, None)
    await until_the_worker_holds(worker)

    report = await operations.stop_steering(name)

    assert report["ending"] == "stopped"
    assert report["kept_round"] is None
    assert instruction_of(operations, name) == (START, "user")


async def test_a_stop_cuts_the_call_of_the_trainer_that_is_going(store, worker):
    claude = ClaudeThatNeverAnswers()
    operations = build_operations(store, worker, claude)
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    operations.steering(name, "exact_match", 3, None)
    await claude.was_asked.wait()

    report = await operations.stop_steering(name)

    assert report["ending"] == "stopped"
    assert report["baseline"] == {"passed": 1, "total": 3}
    assert [(one["number"], one["passed"]) for one in report["rounds"]] == [(1, None)]
    assert instruction_of(operations, name) == (START, "user")


async def test_a_run_that_waits_its_turn_can_be_stopped_and_the_run_before_it_goes_on(operations, worker, claude):
    first = ready(operations)
    operations.write_instruction(TRIAGE, "Classify.")
    operations.import_challenges(
        TRIAGE,
        [
            {
                "input": {"subject": "a", "body": "b"},
                "expected_output": {"category": "billing", "priority": "low", "needs_human": False},
            }
        ],
    )
    worker_answers(worker, [True, True, True])
    worker.hold_every_answer()
    operations.steering(first, "exact_match", 3, None)
    operations.steering(TRIAGE, "exact_match", 3, None)
    await until_the_worker_holds(worker)

    report = await operations.stop_steering(TRIAGE)

    assert report["state"] == "ended"
    assert report["ending"] == "stopped"
    assert report["rounds"] == []
    assert instruction_of(operations, TRIAGE) == ("Classify.", "user")
    assert operations.read_steering_report(first, None)["state"] == "running"

    worker.let_the_answers_go()
    await finish(operations)

    assert operations.read_steering_report(first, None)["ending"] == "nothing_to_do"
    assert operations.read_steering_report(TRIAGE, None)["ending"] == "stopped"


async def test_stop_steering_changes_nothing_when_no_run_is_going(operations, worker, claude):
    name = ready(operations)
    assert await operations.stop_steering(name) == {"name": name, "state": "no_steering_run"}
    worker_answers(worker, [True, True, True])
    await steer(operations, name)

    report = await operations.stop_steering(name)

    assert report["ending"] == "nothing_to_do"
    assert instruction_of(operations, name) == (START, "user")


async def test_stop_steering_needs_a_service_that_exists(operations):
    refusal = await operations.stop_steering("no-such-task@helpdesk.1.0")
    assert refusal.check == NO_SUCH_SERVICE


async def test_after_a_stop_a_new_run_starts_from_round_1(operations, worker, claude):
    name = ready(operations)
    worker_answers(worker, [True, False, False])
    claude.will_reply(wrote("instruction", "Round 1."))
    worker.hold_after(3)
    operations.steering(name, "exact_match", 3, None)
    await until_the_worker_holds(worker)
    await operations.stop_steering(name)
    worker.let_the_answers_go()

    worker_answers(worker, [True, False, False])
    a_round(worker, claude, "Again, round 1.", [True, True, True])
    report = await steer(operations, name)

    assert report["ending"] == "all_passed"
    assert report["kept_round"] == 1
    assert instruction_of(operations, name) == ("Again, round 1.", "steering")
