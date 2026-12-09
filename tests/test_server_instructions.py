import pytest
from mcp.client import Client

from service_builder.server import build_server

pytestmark = pytest.mark.anyio

THE_STEPS_IN_THEIR_ORDER = [
    "write-spec",
    "write-instruction",
    "import-challenges",
    "validate",
    "steering",
    "call-service",
    "service-transition",
]


@pytest.fixture
async def client(operations):
    async with Client(build_server(operations, "<p>a view</p>", "<p>another view</p>")) as connected:
        yield connected


async def test_the_server_tells_claude_what_a_virtual_service_is(client):
    assert "task@project.version" in client.instructions
    assert "drafted, released or retired" in client.instructions


async def test_the_instructions_name_the_steps_of_a_new_service_in_their_order(client):
    places = [client.instructions.index(step) for step in THE_STEPS_IN_THEIR_ORDER]
    assert places == sorted(places)


async def test_the_instructions_say_that_challenges_come_in_any_form(client):
    assert "as a file of any kind, or as text in the chat" in client.instructions


async def test_every_step_the_instructions_name_is_a_tool_for_claude(client):
    tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    for step in THE_STEPS_IN_THEIR_ORDER:
        visibility = (tools[step].meta or {}).get("ui", {}).get("visibility")
        assert visibility != ["app"]


async def test_the_instructions_say_how_to_pass_on_a_refusal(client):
    assert "the next step" in client.instructions
    assert "Nothing was changed" in client.instructions
