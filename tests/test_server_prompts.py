import re

import pytest
from mcp.client import Client
from mcp.server.mcpserver import MCPServer

from service_builder.prompts import register_prompts
from service_builder.server import build_server

pytestmark = pytest.mark.anyio

THE_PROMPTS = ["get-started", "new-service", "continue-service"]
THE_READS_OF_A_SERVICE = [
    "read-spec",
    "read-instruction",
    "read-challenges",
    "read-validation-report",
    "read-steering-report",
]
A_WORD_WITH_A_HYPHEN = r"[a-z]+(?:-[a-z]+)+"


@pytest.fixture
async def client(operations):
    async with Client(build_server(operations, "<p>a view</p>", "<p>another view</p>")) as connected:
        yield connected


async def text_of(client, prompt, filled_in=None):
    answer = await client.get_prompt(prompt, filled_in)
    assert [message.role for message in answer.messages] == ["user"]
    return answer.messages[0].content.text


async def test_the_server_offers_three_prompts_each_with_a_title_and_a_description(client):
    prompts = (await client.list_prompts()).prompts
    assert [(prompt.name, prompt.title) for prompt in prompts] == [
        ("get-started", "Get started"),
        ("new-service", "Build a new service"),
        ("continue-service", "Continue a service"),
    ]
    assert all(prompt.description for prompt in prompts)


async def test_nothing_has_to_be_filled_in(client):
    prompts = (await client.list_prompts()).prompts
    can_be_filled_in = {
        prompt.name: [(argument.name, argument.required) for argument in prompt.arguments or []] for prompt in prompts
    }
    assert can_be_filled_in == {
        "get-started": [],
        "new-service": [("what_it_does", False)],
        "continue-service": [("name", False)],
    }
    described = [argument.description for prompt in prompts for argument in prompt.arguments or []]
    assert len(described) == 2 and all(described)


async def test_get_started_lists_the_services_gives_the_steps_and_changes_nothing(client):
    text = await text_of(client, "get-started")
    assert "call list-services" in text
    assert "the usual steps of building a new service, in their order" in text
    assert text.endswith("Change nothing yet.")


async def test_new_service_carries_what_the_service_should_do_and_goes_one_step_at_a_time(client):
    text = await text_of(client, "new-service", {"what_it_does": "Sort {tickets} by language"})
    assert "What it should do: Sort {tickets} by language\n" in text
    assert "with write-spec" in text
    assert "in the usual order of work" in text
    assert "wait for my answer before you go on" in text


async def test_new_service_with_nothing_filled_in_has_claude_ask_first(client):
    text = await text_of(client, "new-service")
    assert "What it should do: \n" in text
    assert 'If nothing is written after "What it should do", ask me that first.' in text


async def test_continue_service_carries_the_name_and_reads_the_service_before_it_names_the_next_step(client):
    text = await text_of(client, "continue-service", {"name": "ticket-triage@helpdesk.3.0"})
    assert "Its full name: ticket-triage@helpdesk.3.0\n" in text
    places = [text.index(read) for read in THE_READS_OF_A_SERVICE]
    assert places == sorted(places)
    assert places[-1] < text.index("what the next step is")
    assert text.endswith("Change nothing until I say so.")


async def test_continue_service_with_no_name_has_claude_list_the_services_and_ask(client):
    text = await text_of(client, "continue-service")
    assert "Its full name: \n" in text
    assert "call list-services, show me the services, and ask me which one I mean" in text


async def test_every_tool_a_prompt_names_is_a_tool_for_claude(client):
    tools = (await client.list_tools()).tools
    for_claude = {tool.name for tool in tools if (tool.meta or {}).get("ui", {}).get("visibility") != ["app"]}
    texts = " ".join([await text_of(client, prompt) for prompt in THE_PROMPTS])
    named = set(re.findall(A_WORD_WITH_A_HYPHEN, texts))
    assert named == {"list-services", "write-spec", *THE_READS_OF_A_SERVICE}
    assert named <= for_claude


async def test_the_prompts_are_fixed_text_that_needs_no_operation():
    with_no_operations = MCPServer("a server with nothing behind it")
    register_prompts(with_no_operations)
    async with Client(with_no_operations) as connected:
        for prompt in THE_PROMPTS:
            assert await text_of(connected, prompt)
