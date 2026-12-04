import json
import logging
from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from service_builder.operations import Operations
from service_builder.refusal import Refusal

log = logging.getLogger("service_builder.tools")

ServiceName = Annotated[
    str,
    Field(description="The full name of the service, in the form task@project.version, such as invoice-extract@finance.1.0."),
]

ONLY_READS = ToolAnnotations(read_only_hint=True)
CANNOT_BE_UNDONE = ToolAnnotations(read_only_hint=False, destructive_hint=True)

LIST_SERVICES = (
    "Lists every virtual API service: its name, its status (drafted, released or retired) and its description. "
    "Show the result to the user as a table."
)

READ_SPEC = (
    "Reads the spec of one service: its name, its status, its description, and its request and its response as JSON Schema. "
    "It works in every status."
)

SERVICE_TRANSITION = (
    "Releases, retires or deletes one service. None of the three can be undone. "
    "release: a draft becomes released. It is then read-only: it can be read, used and retired. "
    "retire: a released service becomes retired. It can then only be read. "
    "delete: removes a draft, with its challenges, its validation report and its steering run. "
    "Only a draft can be released or deleted, and only a released service can be retired. "
    "Check the status with list-services or read-spec first, and call this tool only when the user asked for the action."
)


def answer(call: str, outcome: dict | Refusal) -> CallToolResult:
    if isinstance(outcome, Refusal):
        log.info("%s refused: %s", call, outcome.check)
        return CallToolResult(
            content=[TextContent(type="text", text=outcome.as_text())],
            structured_content=outcome.as_data(),
            is_error=True,
        )
    log.info("%s done", call)
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(outcome))],
        structured_content=outcome,
    )


def register_tools(mcp: MCPServer, operations: Operations) -> None:
    @mcp.tool(name="list-services", description=LIST_SERVICES, annotations=ONLY_READS)
    async def list_services() -> CallToolResult:
        return answer("list-services", operations.list_services())

    @mcp.tool(name="read-spec", description=READ_SPEC, annotations=ONLY_READS)
    async def read_spec(name: ServiceName) -> CallToolResult:
        return answer("read-spec", operations.read_spec(name))

    @mcp.tool(name="service-transition", description=SERVICE_TRANSITION, annotations=CANNOT_BE_UNDONE)
    async def service_transition(
        name: ServiceName,
        action: Annotated[Literal["release", "retire", "delete"], Field(description="What to do with the service.")],
    ) -> CallToolResult:
        operation = {
            "release": operations.release,
            "retire": operations.retire,
            "delete": operations.delete,
        }[action]
        return answer(f"service-transition {action}", operation(name))
