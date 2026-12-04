import json
import logging
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from service_builder.failure import Failure
from service_builder.operations import Operations
from service_builder.refusal import Refusal

log = logging.getLogger("service_builder.tools")

ServiceName = Annotated[
    str,
    Field(description="The full name of the service, in the form task@project.version, such as invoice-extract@finance.1.0."),
]

ONLY_READS = ToolAnnotations(read_only_hint=True)
CHANGES_A_DRAFT = ToolAnnotations(read_only_hint=False, destructive_hint=False)
CANNOT_BE_UNDONE = ToolAnnotations(read_only_hint=False, destructive_hint=True)

LIST_SERVICES = (
    "Lists every virtual API service: its name, its status (drafted, released or retired) and its description. "
    "Show the result to the user as a table."
)

READ_SPEC = (
    "Reads the spec of one service: its name, its status, its description, and its request and its response as JSON Schema. "
    "It works in every status."
)

WRITE_INSTRUCTION = (
    "Sets the instruction of a draft. The instruction is the prompt that tells the worker model what the service does. "
    "The worker reads only the instruction and the request. It does not see the response schema, "
    "so a good instruction says what each field of the response means. "
    "It takes the place of the instruction the draft had. Only a draft can be changed."
)

READ_INSTRUCTION = (
    "Reads the instruction of one service, and who wrote it: the user, or prompt-steering. "
    "The instruction is null when the service has none yet. It works in every status."
)

CALL_SERVICE = (
    "Uses a service once: sends it one request and returns its response, with the status of the service. "
    "The request must have the fields of the service's request, which read-spec shows. "
    "It works for a drafted and for a released service, and it changes nothing. "
    "When the worker model cannot be reached or gives no usable answer, the answer says which of the two it was."
)

SERVICE_TRANSITION = (
    "Releases, retires or deletes one service. None of the three can be undone. "
    "release: a draft becomes released. It is then read-only: it can be read, used and retired. "
    "retire: a released service becomes retired. It can then only be read. "
    "delete: removes a draft, with its challenges, its validation report and its steering run. "
    "Only a draft can be released or deleted, and only a released service can be retired. "
    "Check the status with list-services or read-spec first, and call this tool only when the user asked for the action."
)


def answer(call: str, outcome: dict | Refusal | Failure) -> CallToolResult:
    if isinstance(outcome, Refusal):
        log.info("%s refused: %s", call, outcome.check)
        return did_not_go_ahead(outcome)
    if isinstance(outcome, Failure):
        log.info("%s failed: %s", call, outcome.failure)
        return did_not_go_ahead(outcome)
    log.info("%s done", call)
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(outcome, ensure_ascii=False))],
        structured_content=outcome,
    )


def did_not_go_ahead(outcome: Refusal | Failure) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=outcome.as_text())],
        structured_content=outcome.as_data(),
        is_error=True,
    )


def register_tools(mcp: MCPServer, operations: Operations) -> None:
    @mcp.tool(name="list-services", description=LIST_SERVICES, annotations=ONLY_READS)
    async def list_services() -> CallToolResult:
        return answer("list-services", operations.list_services())

    @mcp.tool(name="read-spec", description=READ_SPEC, annotations=ONLY_READS)
    async def read_spec(name: ServiceName) -> CallToolResult:
        return answer("read-spec", operations.read_spec(name))

    @mcp.tool(name="write-instruction", description=WRITE_INSTRUCTION, annotations=CHANGES_A_DRAFT)
    async def write_instruction(
        name: ServiceName,
        instruction: Annotated[str, Field(min_length=1, description="The full text of the instruction.")],
    ) -> CallToolResult:
        return answer("write-instruction", operations.write_instruction(name, instruction))

    @mcp.tool(name="read-instruction", description=READ_INSTRUCTION, annotations=ONLY_READS)
    async def read_instruction(name: ServiceName) -> CallToolResult:
        return answer("read-instruction", operations.read_instruction(name))

    @mcp.tool(name="call-service", description=CALL_SERVICE, annotations=ONLY_READS)
    async def call_service(
        name: ServiceName,
        request: Annotated[dict[str, Any], Field(description="The request, as a JSON object with the fields of the service's request.")],
    ) -> CallToolResult:
        return answer("call-service", await operations.call_service(name, request))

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
