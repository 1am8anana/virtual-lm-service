import json

import pytest
from mcp.client import Client

from service_builder.server import build_server
from service_builder.tools import SCHEMA_UI, STEERING_PROGRESS
from tests.conftest import A_SPEC, DRAFT, NOBODY, RELEASED, SUMMARY, TICKET

pytestmark = pytest.mark.anyio

A_VIEW = "<p>the schema UI</p>"
ANOTHER_VIEW = "<p>the steering progress view</p>"
FOR_THE_VIEW_ONLY = ["save-schema", "sync-proposal", "poll-steering"]
VIEW_OF = {
    "write-spec": SCHEMA_UI,
    "save-schema": SCHEMA_UI,
    "sync-proposal": SCHEMA_UI,
    "steering": STEERING_PROGRESS,
    "poll-steering": STEERING_PROGRESS,
}


@pytest.fixture
async def client(operations):
    async with Client(build_server(operations, A_VIEW, ANOTHER_VIEW)) as connected:
        yield connected


NO_ORDER = {"request_order": [], "response_order": []}


def a_spec(**changes) -> dict:
    return {"name": NOBODY, "description": "Sorts tickets.", **A_SPEC, **NO_ORDER, **changes}


async def propose(client, **changes) -> dict:
    result = await client.call_tool("write-spec", a_spec(**changes))
    return result.structured_content


async def test_the_server_has_eighteen_tools(client):
    tools = (await client.list_tools()).tools
    assert len(tools) == 18


async def test_five_tools_point_at_their_view(client):
    tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    for name, view in VIEW_OF.items():
        assert tools[name].meta["ui"]["resourceUri"] == view
        assert tools[name].meta["ui/resourceUri"] == view
    assert [name for name, tool in tools.items() if tool.meta and "ui" in tool.meta] == list(VIEW_OF)


async def test_claude_sees_the_two_tools_that_open_a_view_and_only_a_view_sees_the_other_three(client):
    tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    for name in ["write-spec", "steering"]:
        assert "visibility" not in tools[name].meta["ui"]
    for name in FOR_THE_VIEW_ONLY:
        assert tools[name].meta["ui"]["visibility"] == ["app"]


@pytest.mark.parametrize("uri, html", [(SCHEMA_UI, A_VIEW), (STEERING_PROGRESS, ANOTHER_VIEW)])
async def test_each_view_is_a_resource_that_a_host_can_show(client, uri, html):
    result = await client.read_resource(uri)
    view = result.contents[0]
    assert view.text == html
    assert view.mime_type == "text/html;profile=mcp-app"


async def test_write_spec_answers_in_two_parts(client, store):
    result = await client.call_tool("write-spec", a_spec())
    assert not result.is_error
    words = result.content[0].text
    assert f"`{NOBODY}` is proposed as a new service" in words
    assert "It is not saved yet" in words
    for_the_view = result.structured_content
    assert for_the_view["proposal"]["service_name"] == NOBODY
    assert for_the_view["proposal"]["state"] == "open"
    assert for_the_view["saved_spec"] is None
    assert for_the_view["challenges"] == 0
    assert store.read_service(NOBODY) is None


async def test_write_spec_for_a_draft_with_challenges_says_what_saving_clears(client, operations):
    operations.import_challenges(DRAFT, [{"input": TICKET, "expected_output": SUMMARY}])
    result = await client.call_tool("write-spec", {"name": DRAFT, **A_SPEC, **NO_ORDER})
    words = result.content[0].text
    assert f"`{DRAFT}` is proposed as a change to the draft" in words
    assert "clears the draft's 1 challenges" in words
    assert result.structured_content["challenges"] == 1


async def test_write_spec_that_changes_nothing_says_nothing_about_clearing(client, operations):
    operations.import_challenges(DRAFT, [{"input": TICKET, "expected_output": SUMMARY}])
    saved = operations.read_spec(DRAFT)
    unchanged = {"request_schema": saved["request_schema"], "response_schema": saved["response_schema"]}
    result = await client.call_tool("write-spec", {"name": DRAFT, **unchanged, **NO_ORDER})
    assert "clears" not in result.content[0].text


async def test_a_refused_write_spec_has_the_three_parts_and_no_proposal(client):
    result = await client.call_tool("write-spec", a_spec(name=RELEASED))
    assert result.is_error
    assert result.structured_content["refused"] is True
    assert result.structured_content["check"] == "status_does_not_allow"
    assert "proposal" not in result.structured_content


async def test_save_schema_creates_the_draft_and_answers_with_the_counts(client, store):
    proposed = await propose(client)
    result = await client.call_tool(
        "save-schema",
        {"proposal_id": proposed["proposal"]["id"], **A_SPEC},
    )
    assert not result.is_error
    saved = result.structured_content
    assert saved["name"] == NOBODY
    assert saved["status"] == "drafted"
    assert saved["challenges_cleared"] is False
    assert store.read_service(NOBODY)["description"] == "Sorts tickets."


async def test_a_second_save_of_the_same_proposal_is_refused(client):
    proposed = await propose(client)
    carried = {"proposal_id": proposed["proposal"]["id"], **A_SPEC}
    await client.call_tool("save-schema", carried)
    result = await client.call_tool("save-schema", carried)
    assert result.is_error
    assert result.structured_content["what"] == "This proposal can no longer be saved."


async def test_sync_proposal_keeps_the_edits_and_tells_the_state(client):
    proposed = await propose(client)
    number = proposed["proposal"]["id"]
    edits = {"request": [{"id": "request-0", "name": "title"}], "response": []}
    kept = await client.call_tool("sync-proposal", {"proposal_id": number, "unsaved_edits": edits})
    assert kept.structured_content == {"proposal_id": number, "state": "open", "unsaved_edits": edits}
    asked = await client.call_tool("sync-proposal", {"proposal_id": number})
    assert asked.structured_content == {"proposal_id": number, "state": "open", "unsaved_edits": edits}


async def test_a_newer_proposal_replaces_the_open_one(client):
    first = await propose(client)
    second = await propose(client)
    older = await client.call_tool("sync-proposal", {"proposal_id": first["proposal"]["id"]})
    newer = await client.call_tool("sync-proposal", {"proposal_id": second["proposal"]["id"]})
    assert older.structured_content["state"] == "replaced"
    assert newer.structured_content["state"] == "open"
    assert json.dumps(second["proposal"]["unsaved_edits"]) == "null"


async def test_sync_proposal_for_a_number_nobody_has_is_refused(client):
    result = await client.call_tool("sync-proposal", {"proposal_id": 999})
    assert result.is_error
    assert result.structured_content["what"] == "No proposal has the number 999."


async def start_a_run(client, operations, worker) -> dict:
    worker.hold_every_answer()
    operations.write_instruction(DRAFT, "Summarise the ticket.")
    operations.import_challenges(DRAFT, [{"input": TICKET, "expected_output": SUMMARY}])
    result = await client.call_tool("steering", {"name": DRAFT, "pass_criteria": "exact_match"})
    assert not result.is_error
    return result


async def test_steering_answers_in_two_parts(client, operations, worker):
    result = await start_a_run(client, operations, worker)
    words = result.content[0].text
    assert f"Prompt-steering is started on `{DRAFT}`: pass criteria exact match, round limit 3, 1 challenges." in words
    for_the_view = result.structured_content
    assert for_the_view["name"] == DRAFT
    assert for_the_view["state"] == "waiting"
    assert for_the_view["round_limit"] == 3
    assert for_the_view["starts_from_an_instruction"] is True
    worker.let_the_answers_go()


async def test_poll_steering_gives_the_view_what_read_steering_report_gives_claude(client, operations, worker):
    started = (await start_a_run(client, operations, worker)).structured_content
    polled = await client.call_tool("poll-steering", {"run_id": started["run_id"], "name": DRAFT})
    read = await client.call_tool("read-steering-report", {"name": DRAFT})
    assert polled.structured_content == read.structured_content
    worker.let_the_answers_go()


async def test_a_refused_steering_has_the_three_parts(client):
    result = await client.call_tool("steering", {"name": DRAFT, "pass_criteria": "exact_match"})
    assert result.is_error
    assert result.structured_content["check"] == "service_lacks_something"


async def test_poll_steering_says_when_a_newer_run_took_the_place_of_its_run(client, operations, store):
    older = store.open_steering_run(DRAFT, "exact_match", 3, None, "An instruction.", "user")
    store.open_steering_run(DRAFT, "exact_match", 3, None, "An instruction.", "user")
    polled = await client.call_tool("poll-steering", {"run_id": older, "name": DRAFT})
    assert polled.structured_content == {"name": DRAFT, "run_id": older, "state": "replaced", "replaced_because": "a_newer_run"}


def an_ended_run(store) -> int:
    run = store.open_steering_run(DRAFT, "exact_match", 3, None, "An instruction.", "user")
    store.end_run(store.read_run(run), "failed", None, "The worker could not be reached.", "An instruction.", "user")
    return run


async def test_a_new_run_never_gets_the_number_of_an_earlier_one(store):
    numbers = [store.open_steering_run(DRAFT, "exact_match", 3, None, None, None) for _ in range(3)]
    assert numbers == sorted(set(numbers))


async def test_poll_steering_says_when_the_challenges_changed(client, operations, store):
    run = an_ended_run(store)
    assert isinstance(operations.import_challenges(DRAFT, [{"input": TICKET, "expected_output": SUMMARY}]), dict)
    polled = await client.call_tool("poll-steering", {"run_id": run, "name": DRAFT})
    assert polled.structured_content["replaced_because"] == "the_challenges_changed"


async def test_poll_steering_says_when_the_service_was_deleted(client, operations, store):
    run = an_ended_run(store)
    assert operations.delete(DRAFT)["deleted"]
    polled = await client.call_tool("poll-steering", {"run_id": run, "name": DRAFT})
    assert polled.structured_content["replaced_because"] == "the_service_was_deleted"


SORTED_BY_NAME = {
    "request_schema": {
        "properties": {"body": {"type": "string"}, "subject": {"type": "string"}},
        "required": ["subject", "body"],
        "type": "object",
    },
    "response_schema": {
        "properties": {
            "category": {"type": "string"},
            "needs_human": {"type": "boolean"},
            "priority": {"type": "string"},
        },
        "type": "object",
    },
}
AS_MEANT = {"request_order": ["subject", "body"], "response_order": ["category", "priority", "needs_human"]}


async def test_write_spec_needs_the_two_orders(client):
    tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    required = tools["write-spec"].input_schema["required"]
    assert "request_order" in required
    assert "response_order" in required
    assert "request_order" not in tools["save-schema"].input_schema.get("required", [])


async def test_write_spec_puts_the_fields_in_the_order_it_is_told(client, store):
    proposed = await propose(client, **SORTED_BY_NAME, **AS_MEANT)
    assert list(proposed["proposal"]["request_schema"]["properties"]) == ["subject", "body"]
    assert list(proposed["proposal"]["response_schema"]["properties"]) == ["category", "priority", "needs_human"]
    assert proposed["request_order"] == ["subject", "body"]
    assert proposed["response_order"] == ["category", "priority", "needs_human"]
    kept = store.read_proposal(proposed["proposal"]["id"])
    assert list(kept["response_schema"]["properties"]) == ["category", "priority", "needs_human"]


async def test_a_field_the_order_leaves_out_comes_last_and_a_name_that_is_no_field_is_ignored(client):
    proposed = await propose(client, **SORTED_BY_NAME, request_order=["subject", "nothing"], response_order=["priority"])
    assert proposed["request_order"] == ["subject", "body"]
    assert proposed["response_order"] == ["priority", "category", "needs_human"]


async def test_save_schema_puts_the_fields_in_the_order_the_view_tells(client, store):
    proposed = await propose(client, **SORTED_BY_NAME, **AS_MEANT)
    result = await client.call_tool(
        "save-schema",
        {"proposal_id": proposed["proposal"]["id"], **SORTED_BY_NAME, "request_order": ["body", "subject"], "response_order": ["needs_human"]},
    )
    assert not result.is_error
    saved = store.read_service(NOBODY)
    assert list(saved["request_schema"]["properties"]) == ["body", "subject"]
    assert list(saved["response_schema"]["properties"]) == ["needs_human", "category", "priority"]


async def test_save_schema_with_no_order_keeps_the_fields_as_they_arrive(client, store):
    proposed = await propose(client, **SORTED_BY_NAME, **AS_MEANT)
    await client.call_tool("save-schema", {"proposal_id": proposed["proposal"]["id"], **SORTED_BY_NAME})
    assert list(store.read_service(NOBODY)["request_schema"]["properties"]) == ["body", "subject"]


async def test_both_views_are_told_how_often_to_ask_the_server(operations, worker):
    async with Client(build_server(operations, A_VIEW, ANOTHER_VIEW, view_asks_every_seconds=2.5)) as client:
        proposed = await propose(client)
        assert proposed["ask_every_seconds"] == 2.5
        started = (await start_a_run(client, operations, worker)).structured_content
        assert started["ask_every_seconds"] == 2.5
        polled = await client.call_tool("poll-steering", {"run_id": started["run_id"], "name": DRAFT})
        assert "ask_every_seconds" not in polled.structured_content
        worker.let_the_answers_go()


async def test_a_view_is_told_to_ask_every_five_seconds_when_nothing_is_set(client):
    assert (await propose(client))["ask_every_seconds"] == 5.0
