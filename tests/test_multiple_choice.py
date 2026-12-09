import pytest

from service_builder import run_a_service, schemas
from service_builder.refusal import Refusal
from service_builder.run_a_service import RunAService
from service_builder.tools import WRITE_SPEC
from service_builder.validation import fields_that_differ
from tests.stand_ins import answered

pytestmark = pytest.mark.anyio

NAME = "ticket-topics@helpdesk.1.0"
TOPICS = ["billing", "account", "technical", "shipping"]
MULTIPLE_CHOICE = {"type": "array", "items": {"type": "string", "enum": TOPICS}, "uniqueItems": True}
A_LIST = {"type": "array", "items": {"type": "string"}}
REQUEST = {
    "type": "object",
    "properties": {"ticket": {"type": "string"}, "asked_about": MULTIPLE_CHOICE},
    "required": ["ticket"],
    "additionalProperties": False,
}
RESPONSE = {
    "type": "object",
    "properties": {"topics": MULTIPLE_CHOICE, "keywords": A_LIST},
    "required": ["topics", "keywords"],
    "additionalProperties": False,
}
INSTRUCTION = "Name every topic the ticket is about."
TICKET = {"ticket": "I was charged twice, and now I cannot log in."}


@pytest.fixture
def service(operations) -> str:
    proposed = operations.write_spec(NAME, "Names the topics of a ticket.", REQUEST, RESPONSE)
    operations.save_schema(proposed["proposal"]["id"], REQUEST, RESPONSE, False, "Ploy")
    operations.write_instruction(NAME, INSTRUCTION)
    return NAME


def row(topics: list[str], keywords: list[str]) -> dict:
    return {"input": TICKET, "expected_output": {"topics": topics, "keywords": keywords}}


def test_a_list_that_takes_no_value_twice_is_found_by_its_shape():
    assert schemas.lists_that_take_no_value_twice(RESPONSE) == ["topics"]
    assert schemas.lists_that_take_no_value_twice(REQUEST) == ["asked_about"]
    assert schemas.lists_that_take_no_value_twice({"type": "object"}) == []


def test_a_value_named_twice_and_a_value_outside_the_list_do_not_fit():
    assert schemas.problems({"topics": ["billing", "billing"], "keywords": []}, RESPONSE) == [
        "`topics` names a value twice"
    ]
    assert schemas.problems({"topics": ["billing", "refund"], "keywords": []}, RESPONSE) == [
        "`topics.1` must be one of: billing, account, technical, shipping"
    ]
    assert schemas.problems({"topics": [], "keywords": []}, RESPONSE) == []


async def test_a_value_the_worker_names_twice_counts_once_and_the_first_is_kept(worker):
    worker.will_reply(answered({"topics": ["billing", "account", "billing", "account"], "keywords": ["twice", "twice"]}))
    answer = await RunAService(worker).run(INSTRUCTION, TICKET, RESPONSE)
    assert answer.failure is None
    assert answer.response == {"topics": ["billing", "account"], "keywords": ["twice", "twice"]}


async def test_nothing_else_of_the_workers_answer_is_changed(worker):
    worker.will_reply(answered({"topics": ["billing", "refund", "refund"], "keywords": []}))
    answer = await RunAService(worker).run(INSTRUCTION, TICKET, RESPONSE)
    assert answer.failure == run_a_service.NO_USABLE_ANSWER
    assert "`topics.1` must be one of: billing, account, technical, shipping" in answer.detail


def test_only_in_such_a_list_the_order_does_not_count():
    expected = {"topics": ["billing", "account"], "keywords": ["twice", "login"]}
    assert fields_that_differ({"topics": ["account", "billing"], "keywords": ["twice", "login"]}, expected, ["topics"]) == []
    assert fields_that_differ({"topics": ["account", "billing"], "keywords": ["login", "twice"]}, expected, ["topics"]) == [
        "keywords"
    ]
    assert fields_that_differ({"topics": ["account"], "keywords": ["twice", "login"]}, expected, ["topics"]) == ["topics"]
    assert fields_that_differ({"topics": ["account", "shipping"], "keywords": ["twice", "login"]}, expected, ["topics"]) == [
        "topics"
    ]
    assert fields_that_differ({"keywords": ["twice", "login"]}, expected, ["topics"]) == ["topics"]


async def test_a_validation_passes_the_same_values_in_another_order(operations, worker, service):
    operations.import_challenges(
        service,
        [row(["billing", "account"], ["twice"]), row(["technical"], ["crash"]), row([], [])],
    )
    worker.will_reply(answered({"topics": ["account", "billing", "account"], "keywords": ["twice"]}))
    worker.will_reply(answered({"topics": ["technical", "shipping"], "keywords": ["crash"]}))
    worker.will_reply(answered({"topics": [], "keywords": []}))

    report = await operations.validate(service, "exact_match")

    assert [(result["passed"], result["why"]) for result in report["results"]] == [
        (True, "exact_match"),
        (False, "not_an_exact_match"),
        (True, "exact_match"),
    ]
    assert report["results"][0]["answer"] == {"topics": ["account", "billing"], "keywords": ["twice"]}
    assert report["results"][1]["fields_that_differ"] == ["topics"]


async def test_a_call_gives_each_value_once(operations, worker, service):
    worker.will_reply(answered({"topics": ["technical", "technical"], "keywords": []}))
    answer = await operations.call_service(service, TICKET)
    assert answer["response"] == {"topics": ["technical"], "keywords": []}


async def test_a_request_that_names_a_value_twice_is_refused(operations, worker, service):
    refusal = await operations.call_service(service, {**TICKET, "asked_about": ["billing", "billing"]})
    assert isinstance(refusal, Refusal)
    assert "`asked_about` names a value twice" in refusal.why
    assert worker.asked == []


def test_a_challenge_that_names_a_value_twice_is_refused(operations, service):
    refusal = operations.import_challenges(service, [row(["billing", "billing"], [])])
    assert isinstance(refusal, Refusal)
    assert refusal.why == "Row 1: `expected_output.topics` names a value twice."


def test_write_spec_tells_claude_the_shape_of_a_multiple_choice_field():
    assert "seven kinds of field" in WRITE_SPEC
    assert "an array with `uniqueItems` set to true whose `items` are a string with `enum`" in WRITE_SPEC
    assert "Multiple choice: several of a fixed list, none twice" in WRITE_SPEC
