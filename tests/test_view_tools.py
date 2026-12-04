import json

import pytest
from mcp.client import Client

from service_builder.server import build_server
from service_builder.tools import SCHEMA_UI
from tests.conftest import A_SPEC, DRAFT, NOBODY, RELEASED, SUMMARY, TICKET

pytestmark = pytest.mark.anyio

A_VIEW = "<p>the schema UI</p>"
FOR_THE_VIEW_ONLY = ["save-schema", "sync-proposal"]


@pytest.fixture
async def client(operations):
    async with Client(build_server(operations, A_VIEW)) as connected:
        yield connected


def a_spec(**changes) -> dict:
    return {"name": NOBODY, "description": "Sorts tickets.", **A_SPEC, **changes}


async def propose(client, **changes) -> dict:
    result = await client.call_tool("write-spec", a_spec(**changes))
    return result.structured_content


async def test_the_server_has_seventeen_tools(client):
    tools = (await client.list_tools()).tools
    assert len(tools) == 17


async def test_the_three_spec_tools_point_at_the_schema_ui(client):
    tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    for name in ["write-spec", *FOR_THE_VIEW_ONLY]:
        assert tools[name].meta["ui"]["resourceUri"] == SCHEMA_UI
        assert tools[name].meta["ui/resourceUri"] == SCHEMA_UI


async def test_claude_sees_write_spec_and_only_a_view_sees_the_other_two(client):
    tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    assert "visibility" not in tools["write-spec"].meta["ui"]
    for name in FOR_THE_VIEW_ONLY:
        assert tools[name].meta["ui"]["visibility"] == ["app"]


async def test_the_schema_ui_is_a_resource_that_a_host_can_show(client):
    result = await client.read_resource(SCHEMA_UI)
    view = result.contents[0]
    assert view.text == A_VIEW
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
    result = await client.call_tool("write-spec", {"name": DRAFT, **A_SPEC})
    words = result.content[0].text
    assert f"`{DRAFT}` is proposed as a change to the draft" in words
    assert "clears the draft's 1 challenges" in words
    assert result.structured_content["challenges"] == 1


async def test_write_spec_that_changes_nothing_says_nothing_about_clearing(client, operations):
    operations.import_challenges(DRAFT, [{"input": TICKET, "expected_output": SUMMARY}])
    saved = operations.read_spec(DRAFT)
    unchanged = {"request_schema": saved["request_schema"], "response_schema": saved["response_schema"]}
    result = await client.call_tool("write-spec", {"name": DRAFT, **unchanged})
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
