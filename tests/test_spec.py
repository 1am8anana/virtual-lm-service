import pytest

from service_builder.refusal import (
    CALL_CARRIES_SOMETHING_UNACCEPTABLE,
    NAME_DOES_NOT_FIT,
    RUN_IS_GOING,
    STATUS_DOES_NOT_ALLOW,
)
from tests.conftest import DRAFT, RELEASED, RETIRED, start_steering_run, start_validation_report

NEW = "refund-check@finance.1.0"
REQUEST = {
    "type": "object",
    "properties": {"message": {"type": "string", "description": "What the customer wrote"}},
    "required": ["message"],
    "additionalProperties": False,
}
RESPONSE = {
    "type": "object",
    "properties": {
        "wants_refund": {"type": "boolean", "description": "Whether the customer asks for money back"},
        "amount": {"type": "number", "description": "The amount asked for"},
    },
    "required": ["wants_refund"],
    "additionalProperties": False,
}
ROWS = [{"input": {"subject": "a", "body": "b"}, "expected_output": {"summary": "c"}}]


def count(store, table: str) -> int:
    return store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def propose(operations, name: str = NEW, request=REQUEST, response=RESPONSE, description="Finds refund requests.") -> dict:
    return operations.write_spec(name, description, request, response)


def save(operations, proposed: dict, request=None, response=None, clear=False, teammate="Ploy"):
    proposal = proposed["proposal"]
    return operations.save_schema(
        proposal["id"],
        request or proposal["request_schema"],
        response or proposal["response_schema"],
        clear,
        teammate,
    )


def test_flow_a1_a_proposal_for_a_new_name_saves_nothing(operations, store):
    proposed = propose(operations)

    assert proposed["proposal"]["state"] == "open"
    assert proposed["proposal"]["service_name"] == NEW
    assert proposed["proposal"]["request_schema"] == REQUEST
    assert proposed["proposal"]["unsaved_edits"] is None
    assert proposed["saved_spec"] is None
    assert proposed["challenges"] == 0
    assert store.read_service(NEW) is None
    assert count(store, "service") == 6


def test_flow_a1_the_first_save_creates_the_draft_and_records_who_pressed_the_button(operations, store):
    proposed = propose(operations)

    saved = save(operations, proposed, teammate="Narin")

    assert saved == {
        "name": NEW,
        "status": "drafted",
        "request_fields": 1,
        "response_fields": 2,
        "challenges_cleared": False,
    }
    service = store.read_service(NEW)
    assert service["created_by"] == "Narin"
    assert service["description"] == "Finds refund requests."
    assert service["request_schema"] == REQUEST
    assert operations.sync_proposal(proposed["proposal"]["id"], None)["state"] == "saved"


def test_what_is_saved_is_what_the_view_sends_with_the_users_edits(operations, store):
    proposed = propose(operations)
    edited = {**RESPONSE, "properties": {**RESPONSE["properties"], "reason": {"type": "string"}}}

    save(operations, proposed, response=edited)

    assert store.read_service(NEW)["response_schema"] == edited


def test_a_name_that_does_not_fit_is_refused_before_anything_is_kept(operations, store):
    refusal = propose(operations, name="ticket-triage@helpdesk.v3")

    assert refusal.check == NAME_DOES_NOT_FIT
    assert "The version, `v3`" in refusal.why
    assert count(store, "proposal") == 0


@pytest.mark.parametrize(
    "request_schema, response_schema, said",
    [
        ("a text", RESPONSE, "The request: it is not a JSON object."),
        ({"type": "string"}, RESPONSE, "The request: its type is not object."),
        (REQUEST, {"type": "object", "properties": {"x": {"type": "wrong"}}}, "The response: it is not a valid JSON Schema"),
        ({"type": "array"}, ["a list"], "The request: its type is not object. The response: it is not a JSON object."),
    ],
)
def test_a_spec_that_is_not_two_json_schemas_of_an_object_is_refused(operations, store, request_schema, response_schema, said):
    for name in [NEW, DRAFT]:
        refusal = propose(operations, name=name, request=request_schema, response=response_schema)
        assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
        assert refusal.why.startswith(said)
    assert count(store, "proposal") == 0


def test_a_change_to_a_draft_hands_the_view_the_saved_spec_and_the_number_of_challenges(operations):
    operations.import_challenges(DRAFT, ROWS)

    proposed = propose(operations, name=DRAFT, description=None)

    assert proposed["saved_spec"]["name"] == DRAFT
    assert proposed["saved_spec"]["status"] == "drafted"
    assert proposed["challenges"] == 1
    assert proposed["proposal"]["description"] == "Summarizes a helpdesk ticket in one sentence."


@pytest.mark.parametrize("name", [RELEASED, RETIRED])
def test_a_released_or_a_retired_service_takes_no_proposal(operations, store, name):
    refusal = propose(operations, name=name)
    assert refusal.check == STATUS_DOES_NOT_ALLOW
    assert count(store, "proposal") == 0


def test_no_proposal_and_no_save_while_a_run_is_going(operations, store):
    proposed = propose(operations, name=DRAFT)
    start_steering_run(store, DRAFT, "running")

    assert propose(operations, name=DRAFT).check == RUN_IS_GOING
    assert save(operations, proposed).check == RUN_IS_GOING


def test_flow_c_saving_a_change_to_a_draft_with_challenges_needs_the_users_agreement(operations, store):
    operations.write_instruction(DRAFT, "Summarize.")
    store.write_review_standard(DRAFT, "Facts must match.", "chat_side")
    operations.import_challenges(DRAFT, ROWS)
    start_validation_report(store, DRAFT, "finished")
    start_steering_run(store, DRAFT, "ended")
    proposed = propose(operations, name=DRAFT)

    refusal = save(operations, proposed, clear=False)

    assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert "which has 1 challenges" in refusal.what
    assert "The review standard is kept." in refusal.next_step
    assert count(store, "challenge") == 1
    assert store.read_service(DRAFT)["request_schema"] != REQUEST

    saved = save(operations, proposed, clear=True)

    assert saved["challenges_cleared"] is True
    assert count(store, "challenge") == 0
    assert count(store, "validation") == 0
    assert count(store, "steering_run") == 0
    service = store.read_service(DRAFT)
    assert service["request_schema"] == REQUEST
    assert service["instruction"] == "Summarize."
    assert service["review_standard"] == "Facts must match."


def test_a_change_to_the_description_alone_does_not_touch_the_challenges(operations, store):
    operations.import_challenges(DRAFT, ROWS)
    saved_spec = operations.read_spec(DRAFT)
    proposed = propose(
        operations,
        name=DRAFT,
        request=saved_spec["request_schema"],
        response=saved_spec["response_schema"],
        description="A new description.",
    )

    saved = save(operations, proposed, clear=False)

    assert saved["challenges_cleared"] is False
    assert count(store, "challenge") == 1
    assert store.read_service(DRAFT)["description"] == "A new description."


def test_flow_d_a_newer_proposal_replaces_the_open_one_and_the_older_view_can_no_longer_save(operations, store):
    first = propose(operations)
    second = propose(operations, description="Finds refund requests, in any language.")

    assert operations.sync_proposal(first["proposal"]["id"], None)["state"] == "replaced"
    assert operations.sync_proposal(second["proposal"]["id"], None)["state"] == "open"
    refusal = save(operations, first)
    assert refusal.check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert refusal.why == f"A newer proposal for `{NEW}` has taken the place of this one."
    assert store.read_service(NEW) is None

    save(operations, second)
    assert store.read_service(NEW)["description"] == "Finds refund requests, in any language."


def test_a_proposal_is_saved_once(operations):
    proposed = propose(operations)
    save(operations, proposed)

    refusal = save(operations, proposed)

    assert refusal.why == "This proposal was saved already."


def test_flow_k_unsaved_edits_are_kept_as_they_are_typed_and_given_back_to_a_reloaded_view(operations):
    proposed = propose(operations)
    proposal_id = proposed["proposal"]["id"]
    edits = {"response": [{"field": "wants_refund", "rename_to": "refund_requested"}]}

    answer = operations.sync_proposal(proposal_id, edits)

    assert answer == {"proposal_id": proposal_id, "state": "open", "unsaved_edits": edits}
    assert operations.sync_proposal(proposal_id, None)["unsaved_edits"] == edits


def test_flow_k_the_server_merges_nothing_into_a_new_proposal(operations):
    first = propose(operations)
    operations.sync_proposal(first["proposal"]["id"], {"typed": "something"})

    second = propose(operations)

    assert second["proposal"]["unsaved_edits"] is None
    assert second["proposal"]["request_schema"] == REQUEST


def test_edits_typed_into_a_replaced_view_are_not_kept(operations):
    first = propose(operations)
    operations.sync_proposal(first["proposal"]["id"], {"typed": "before"})
    propose(operations)

    answer = operations.sync_proposal(first["proposal"]["id"], {"typed": "after"})

    assert answer["state"] == "replaced"
    assert answer["unsaved_edits"] == {"typed": "before"}


def test_a_proposal_is_never_removed_and_an_open_one_outlives_its_service(operations, store):
    first = propose(operations, name=DRAFT)
    save(operations, first)
    second = propose(operations, name=DRAFT, description="Still open.")
    operations.delete(DRAFT)

    assert count(store, "proposal") == 2
    assert store.read_service(DRAFT) is None

    saved = save(operations, second, teammate="Krit")

    assert saved["status"] == "drafted"
    assert store.read_service(DRAFT)["created_by"] == "Krit"
    assert store.read_service(DRAFT)["description"] == "Still open."


def test_a_view_that_names_no_proposal_is_refused(operations):
    assert operations.sync_proposal(999, None).check == CALL_CARRIES_SOMETHING_UNACCEPTABLE
    assert operations.save_schema(999, REQUEST, RESPONSE, False, "Ploy").check == CALL_CARRIES_SOMETHING_UNACCEPTABLE


def test_a_save_with_no_teammate_name_records_unknown(operations, store):
    save(operations, propose(operations), teammate="")
    assert store.read_service(NEW)["created_by"] == "unknown"
