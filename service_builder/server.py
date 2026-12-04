from mcp.server.mcpserver import MCPServer

from service_builder.call_checks import CallChecks
from service_builder.http_endpoint import register_http_endpoint
from service_builder.operations import Operations
from service_builder.run_a_service import RunAService
from service_builder.settings import SERVER_NAME, Settings
from service_builder.store import Store
from service_builder.tools import register_tools
from service_builder.validation import Validation
from service_builder.worker_client import WorkerClient

INSTRUCTIONS = (
    "The Virtual API Service Builder lets a team design, test and release virtual API services. "
    "A virtual service is a named, versioned API whose answers come from a language model that follows an instruction, "
    "with a fixed request and a fixed response. "
    "Every service is identified by its full name, in the form task@project.version. "
    "A service is drafted, released or retired. "
    "When a call is refused, the answer is marked as an error and has three parts: "
    "what is the case, why the call cannot go ahead, and the next step. "
    "Nothing was changed. Pass the refusal on to the user in your own words."
)


def build_worker_client(settings: Settings) -> WorkerClient:
    return WorkerClient(
        url=settings.worker_url,
        slots=settings.worker_slots,
        time_limit_seconds=settings.worker_time_limit_seconds,
    )


def build_server(settings: Settings, store: Store, worker: WorkerClient) -> MCPServer:
    checks = CallChecks(store, most_challenges=settings.most_challenges)
    run_a_service = RunAService(worker)
    operations = Operations(
        store=store,
        checks=checks,
        run_a_service=run_a_service,
        validation=Validation(store, run_a_service),
        validate_wait_seconds=settings.validate_wait_seconds,
    )
    mcp = MCPServer(SERVER_NAME, instructions=INSTRUCTIONS)
    register_tools(mcp, operations)
    register_http_endpoint(mcp, operations)
    return mcp
