from mcp.server.apps import Apps
from mcp.server.mcpserver import MCPServer

from service_builder.call_checks import CallChecks
from service_builder.claude_api_client import ClaudeApiClient, Limits
from service_builder.http_endpoint import register_http_endpoint
from service_builder.operations import Operations
from service_builder.prompts import register_prompts
from service_builder.reviewers import Reviewers
from service_builder.run_a_service import RunAService
from service_builder.settings import SERVER_NAME, Settings
from service_builder.steering_engine import SteeringEngine
from service_builder.store import Store
from service_builder.tools import SCHEMA_UI, STEERING_PROGRESS, register_tools, register_view_tools
from service_builder.trainer import Trainer
from service_builder.validation import Validation
from service_builder.worker_client import WorkerClient

INSTRUCTIONS = (
    "The Virtual API Service Builder lets a team design, test and release virtual API services. "
    "A virtual service is a named, versioned API whose answers come from a language model that follows an instruction, "
    "with a fixed request and a fixed response. "
    "Every service is identified by its full name, in the form task@project.version. "
    "A service is drafted, released or retired. "
    "The usual order of work on a new service is this. "
    "First, write-spec proposes the request and the response, and the user saves them with the Save schema button "
    "of the view that opens. That first save creates the draft. "
    "Second, write-instruction saves the instruction, when the user has one. "
    "Third, import-challenges saves the challenges: example inputs, each with the output that is expected. "
    "The user can give them as a file of any kind, or as text in the chat. "
    "Fourth, validate tests the instruction on the challenges. "
    "Fifth, steering has the trainer write a better instruction, "
    "when challenges fail or the draft has no instruction yet. stop-steering stops a run that the user no longer wants. "
    "Sixth, call-service tries the service on one request, and service-transition releases it. "
    "This order is a guide. Take each step when the user asks for it, and then say what the next step could be. "
    "The user can also call a service over plain HTTP, with cURL or Postman on their own computer: "
    "POST http://localhost:8765/services/<full name>, with the header Content-Type: application/json "
    "and the request as the JSON body. The description of call-service has the details. "
    "A call that comes too early is refused, and the refusal names what is missing. "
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


def build_operations(settings: Settings, store: Store, worker: WorkerClient, claude: ClaudeApiClient) -> Operations:
    run_a_service = RunAService(worker)
    limits = Limits(settings.claude_time_limit_seconds, settings.claude_most_tokens)
    limits_in_a_run = Limits(settings.trainer_time_limit_in_a_run_seconds, settings.trainer_most_tokens_in_a_run)
    reviewers = Reviewers(claude, settings.reviewer_model, settings.longest_explanation, limits)
    validation = Validation(store, run_a_service, reviewers, settings.most_results_for_one_reviewer)
    trainer = Trainer(claude, settings.trainer_model, limits, limits_in_a_run)
    return Operations(
        store=store,
        checks=CallChecks(store, most_challenges=settings.most_challenges),
        run_a_service=run_a_service,
        validation=validation,
        trainer=trainer,
        steering_engine=SteeringEngine(store, validation, trainer),
        validate_wait_seconds=settings.validate_wait_seconds,
        default_round_limit=settings.default_round_limit,
    )


def build_server(
    operations: Operations,
    schema_ui: str,
    steering_progress: str,
    view_asks_every_seconds: float = Settings.view_asks_every_seconds,
) -> MCPServer:
    apps = Apps()
    register_view_tools(apps, operations, view_asks_every_seconds)
    apps.add_html_resource(SCHEMA_UI, schema_ui, name="Schema UI", prefers_border=True)
    apps.add_html_resource(STEERING_PROGRESS, steering_progress, name="Steering progress", prefers_border=True)
    mcp = MCPServer(SERVER_NAME, instructions=INSTRUCTIONS, extensions=[apps])
    register_tools(mcp, operations)
    register_prompts(mcp)
    register_http_endpoint(mcp, operations)
    return mcp
