import asyncio

import pytest

from service_builder import claude_api_client, worker_client
from service_builder.claude_api_client import ClaudeReply
from service_builder.worker_client import WorkerReply
from tests.conftest import DRAFT, build_operations
from tests.stand_ins import StandInClaude, answered, review, reviewed

pytestmark = pytest.mark.anyio

INSTRUCTION = "A secret instruction that no reviewer may see."
STANDARD = "Different wording is accepted. Every fact of the expected summary must be there."


def rows(count: int) -> list[dict]:
    return [
        {
            "input": {"subject": f"Subject {number}", "body": f"Body {number}"},
            "expected_output": {"summary": f"Summary {number}"},
        }
        for number in range(1, count + 1)
    ]


def count(store, table: str) -> int:
    return store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


async def ready(operations, challenges: int) -> str:
    operations.write_instruction(DRAFT, INSTRUCTION)
    operations.import_challenges(DRAFT, rows(challenges))
    await operations.write_review_standard(DRAFT, STANDARD, None)
    return DRAFT


async def test_flow_i2_only_the_answers_that_do_not_match_go_to_a_reviewer(operations, worker, claude):
    name = await ready(operations, 4)
    worker.will_reply(answered({"summary": "Summary 1"}))
    worker.will_reply(answered({"summary": "In other words 2"}))
    worker.will_reply(WorkerReply(worker_client.TOO_LATE))
    worker.will_reply(answered({"summary": "Wrong 4"}))
    claude.will_reply(reviewed([review(2, "pass", [], "It does not say if short forms count."), review(4, "fail", ["summary"])]))

    report = await operations.validate(name, "review")

    assert len(claude.asked) == 1
    given = claude.asked[0]["given"]
    assert given["review_standard"] == STANDARD
    assert given["challenges"] == [
        {
            "challenge": 2,
            "input": {"subject": "Subject 2", "body": "Body 2"},
            "expected_output": {"summary": "Summary 2"},
            "worker_result": {"summary": "In other words 2"},
            "fields_that_differ": ["summary"],
        },
        {
            "challenge": 4,
            "input": {"subject": "Subject 4", "body": "Body 4"},
            "expected_output": {"summary": "Summary 4"},
            "worker_result": {"summary": "Wrong 4"},
            "fields_that_differ": ["summary"],
        },
    ]
    assert INSTRUCTION not in str(claude.asked[0])

    assert report["state"] == "finished"
    assert report["pass_criteria"] == "review"
    assert report["review_standard_used"] == STANDARD
    assert [(result["number"], result["passed"], result["why"]) for result in report["results"]] == [
        (1, True, "exact_match"),
        (2, True, "reviewers_verdict"),
        (3, False, "no_usable_answer"),
        (4, False, "reviewers_verdict"),
    ]
    assert report["results"][1]["review_verdict"] == "pass"
    assert report["results"][1]["review_standard_gap"] == "It does not say if short forms count."
    assert report["results"][3]["review_failed_fields"] == ["summary"]
    assert "review_verdict" not in report["results"][0]
    assert report["digest"] == {
        "passed": 2,
        "failed": 2,
        "total": 4,
        "failed_challenges": [
            {"number": 3, "why": "no_usable_answer", "failed_fields": []},
            {
                "number": 4,
                "why": "reviewers_verdict",
                "failed_fields": ["summary"],
                "explanation": "Explanation for challenge 4.",
            },
        ],
        "standard_gaps": [{"number": 2, "standard_gap": "It does not say if short forms count."}],
    }


async def test_when_every_answer_matches_no_reviewer_is_called(operations, worker, claude):
    name = await ready(operations, 2)
    worker.will_reply(answered({"summary": "Summary 1"}))
    worker.will_reply(answered({"summary": "Summary 2"}))

    report = await operations.validate(name, "review")

    assert report["digest"]["passed"] == 2
    assert claude.asked == []


async def test_the_mismatches_are_split_into_batches_of_up_to_ten(operations, worker, claude, store):
    name = await ready(operations, 23)
    for number in range(1, 24):
        worker.will_reply(answered({"summary": f"Other {number}"}))
    claude.will_reply(reviewed([review(number, "pass", []) for number in range(1, 11)]))
    claude.will_reply(reviewed([review(number, "pass", []) for number in range(11, 21)]))
    claude.will_reply(reviewed([review(number, "pass", []) for number in range(21, 24)]))

    report = await operations.validate(name, "review")

    assert [len(asked["given"]["challenges"]) for asked in claude.asked] == [10, 10, 3]
    assert report["digest"]["passed"] == 23
    row = store.db.execute("SELECT batches_done, batches_total FROM validation").fetchone()
    assert (row["batches_done"], row["batches_total"]) == (3, 3)


class ClaudeThatTakesAMoment(StandInClaude):
    def __init__(self):
        super().__init__()
        self.seen: list[str] = []

    async def ask(self, role, model, rules, given, answer_schema, limits):
        first = given.in_this_call_only["challenges"][0]["challenge"]
        self.seen.append(f"the batch from {first} is sent")
        await asyncio.sleep(0.01)
        self.seen.append(f"the batch from {first} is judged")
        return await super().ask(role, model, rules, given, answer_schema, limits)


async def test_the_first_batch_goes_alone_and_the_others_go_at_the_same_time(store, worker):
    claude = ClaudeThatTakesAMoment()
    operations = build_operations(store, worker, claude)
    name = await ready(operations, 23)
    for number in range(1, 24):
        worker.will_reply(answered({"summary": f"Other {number}"}))
    claude.will_reply(reviewed([review(number, "pass", []) for number in range(1, 11)]))
    claude.will_reply(reviewed([review(number, "pass", []) for number in range(11, 21)]))
    claude.will_reply(reviewed([review(number, "pass", []) for number in range(21, 24)]))

    report = await operations.validate(name, "review")

    assert report["digest"]["passed"] == 23
    assert claude.seen == [
        "the batch from 1 is sent",
        "the batch from 1 is judged",
        "the batch from 11 is sent",
        "the batch from 21 is sent",
        "the batch from 11 is judged",
        "the batch from 21 is judged",
    ]


async def test_when_the_reviewer_of_the_first_batch_cannot_be_reached_no_other_batch_is_sent(operations, worker, claude):
    name = await ready(operations, 23)
    for number in range(1, 24):
        worker.will_reply(answered({"summary": f"Other {number}"}))
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."))
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."))

    report = await operations.validate(name, "review")

    assert report["state"] == "stopped"
    assert [len(asked["given"]["challenges"]) for asked in claude.asked] == [10, 10]
    assert claude.asked[0] == claude.asked[1]


async def test_the_size_of_a_batch_is_a_setting(store, worker, claude):
    operations = build_operations(store, worker, claude, most_results_for_one_reviewer=2)
    name = await ready(operations, 3)
    for number in range(1, 4):
        worker.will_reply(answered({"summary": f"Other {number}"}))
    claude.will_reply(reviewed([review(1, "pass", []), review(2, "pass", [])]))
    claude.will_reply(reviewed([review(3, "pass", [])]))

    await operations.validate(name, "review")

    assert [len(asked["given"]["challenges"]) for asked in claude.asked] == [2, 1]


async def test_a_review_that_could_not_be_completed_fails_its_challenges_without_a_verdict(operations, worker, claude):
    name = await ready(operations, 2)
    worker.will_reply(answered({"summary": "Other 1"}))
    worker.will_reply(answered({"summary": "Summary 2"}))
    claude.will_reply(reviewed([]))
    claude.will_reply(reviewed([]))

    report = await operations.validate(name, "review")

    assert report["state"] == "finished"
    assert report["results"][0] == {
        "number": 1,
        "expected_output": {"summary": "Summary 1"},
        "answer": {"summary": "Other 1"},
        "passed": False,
        "why": "review_could_not_be_completed",
        "fields_that_differ": ["summary"],
    }
    assert report["digest"]["failed_challenges"] == [
        {"number": 1, "why": "review_could_not_be_completed", "failed_fields": ["summary"]}
    ]


async def test_a_reviewer_that_cannot_be_reached_stops_the_validation(operations, worker, claude, store):
    name = await ready(operations, 2)
    worker.will_reply(answered({"summary": "Other 1"}))
    worker.will_reply(answered({"summary": "Other 2"}))
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."))
    claude.will_reply(ClaudeReply(claude_api_client.NOT_REACHED, detail="There is no connection to the Claude API."))

    report = await operations.validate(name, "review")

    assert report["state"] == "stopped"
    assert report["stopped_because"] == "A reviewer could not be reached. There is no connection to the Claude API."
    assert "results" not in report
    assert count(store, "result") == 0


async def test_exact_match_never_calls_a_reviewer_and_records_no_standard(operations, worker, claude):
    name = await ready(operations, 1)
    worker.will_reply(answered({"summary": "Other 1"}))

    report = await operations.validate(name, "exact_match")

    assert claude.asked == []
    assert report["review_standard_used"] is None
    assert report["results"][0]["why"] == "not_an_exact_match"


async def test_the_report_keeps_its_own_copy_of_the_standard(operations, worker, claude):
    name = await ready(operations, 1)
    worker.will_reply(answered({"summary": "Summary 1"}))
    await operations.validate(name, "review")

    await operations.write_review_standard(name, "A newer standard.", None)

    assert operations.read_validation_report(name)["review_standard_used"] == STANDARD
