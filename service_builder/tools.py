import json
import logging
from typing import Annotated, Any, Literal

from mcp.server.apps import Apps
from mcp.server.mcpserver import Context, MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from service_builder.failure import Failure
from service_builder.operations import Operations
from service_builder.refusal import Refusal
from service_builder.settings import TEAMMATE_HEADER

log = logging.getLogger("service_builder.tools")

ServiceName = Annotated[
    str,
    Field(description="The full name of the service, in the form task@project.version, such as invoice-extract@finance.1.0."),
]

JsonSchema = Annotated[
    dict[str, Any],
    Field(description="A JSON Schema of an object: `type` is `object`, and `properties` holds the fields."),
]

OrderOfTheRequest = Annotated[
    list[str],
    Field(description="The names of the request's fields, in the order the user should see them."),
]
OrderOfTheResponse = Annotated[
    list[str],
    Field(description="The names of the response's fields, in the order the user should see them."),
]

ONLY_READS = ToolAnnotations(read_only_hint=True)
CHANGES_THINGS = ToolAnnotations(read_only_hint=False, destructive_hint=True)
PROPOSES = ToolAnnotations(read_only_hint=False, destructive_hint=False)

SCHEMA_UI = "ui://virtual-api-service/schema-ui.html"
STEERING_PROGRESS = "ui://virtual-api-service/steering-progress.html"

WRITE_SPEC = (
    "Proposes the request and the response of a service, and opens the schema UI in the conversation. "
    "There the user checks the fields, adjusts them and presses Save schema. "
    "This call saves nothing: only the Save schema button saves, and for a new name that first save creates the draft. "
    "Use it to create a service, and to change the request or the response of a draft. "
    "Only a draft can be changed: for a released or a retired service, propose a new version under a new name. "
    "`request_schema` and `response_schema` are each a JSON Schema of an object: `type` is `object`, "
    "and `properties` holds the fields. Give every field a `description`, and list the fields that must be present "
    "under `required`. "
    "Keep the fields flat where the task allows, because the user can only edit seven kinds of field in the view: "
    "a string (shown as Text), an integer (Whole number), a number (Decimal number), a boolean (Yes/No), "
    "a string with `enum` (Choice: one of a fixed list), "
    "an array with `uniqueItems` set to true whose `items` are a string with `enum` "
    "(Multiple choice: several of a fixed list, none twice), and an array of strings (List: free texts). "
    "For Multiple choice write all three parts, `type`, `items` and `uniqueItems`, or the user cannot edit the field. "
    "Anything else, such as a nested object or a limit, is shown read-only there and is changed through you. "
    "`request_order` and `response_order` list the names of the fields in the order the user should see them, "
    "and the worker writes its answer in the order of the response. Always fill both, with every field: "
    "the order inside a schema can get lost on the way to the server, and a list keeps it. "
    "`description` says in a sentence or two what the service does. Pass it for a new service. "
    "Left out, a draft keeps the description it has. "
    "The user may edit the proposal in the view before saving. The view tells you about unsaved edits in the background: "
    "when you propose again for the same service, start from those edits and say what you kept. "
    "A new proposal takes the place of the open one for that name, and the older view can no longer save. "
    "After this call, ask the user to check the fields and to press Save schema. Do not repeat the fields as text. "
    "When the user has saved, a line that says so arrives in the chat: go on with the next step then."
)

SAVE_SCHEMA = (
    "Saves the request and the response of a proposal as the spec of its service. For a new name it creates the draft. "
    "Only the schema UI calls it, when the user presses Save schema."
)

SYNC_PROPOSAL = (
    "Keeps the unsaved edits of a proposal, and answers with the state of the proposal: open, saved or replaced. "
    "Only the schema UI calls it."
)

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

IMPORT_CHALLENGES = (
    "Stores the challenges of a draft: the test cases that validation and prompt-steering run. "
    "Each row is an object with `input`, which has the fields of the service's request, "
    "and `expected_output`, which has the fields of its response. "
    "The user can give the challenges in any form: a file of any kind, such as .xlsx, .csv, JSON, a PDF "
    "or a picture, or rows typed or pasted into the chat. Do not ask for another format. "
    "Prepare the rows yourself: "
    "1. Call read-spec first, to know the fields and their types. "
    "2. Read the rows from what the user gave. Parse a file of rows and columns, such as .xlsx or .csv, "
    "with code in your sandbox, and do not retype its rows. Read anything else yourself. "
    "3. Work out from the field names which parts are the input and which are the expected output. "
    "4. Convert each value to the type its field needs, for example the text \"true\" to true. "
    "The server converts nothing. "
    "5. Fit a value to the spec when its meaning is clear, for example \"Thai\" to the choice `th`. "
    "Ask the user first when the columns are unclear, or when fitting a value would be a guess. "
    "If you find no challenges in what the user gave, say so and do not call this tool. "
    "An import takes 1 to 100 rows and is all or nothing: if any row does not fit, nothing is stored, "
    "and the refusal lists every such row by its number, counted from 1 in the order sent. "
    "An import takes the place of every challenge the draft already has, "
    "and removes its validation report and its steering run, without asking. "
    "Afterwards, show the stored rows back to the user so they can check them, "
    "name every value you changed in step 5, and say what was removed. Only a draft can be changed."
)

READ_CHALLENGES = (
    "Reads every challenge of one service: its number, its input and its expected output. "
    "Show them to the user as a table. It works in every status."
)

WRITE_REVIEW_STANDARD = (
    "Saves the review standard of a draft: a written description of how an answer that does not equal the expected output "
    "is judged, which differences are acceptable and which are not. Reviewers judge by it in review mode. "
    "There are two ways. With `standard`, that text is saved as written: use it when the user has said how results "
    "should be judged, or when you wrote the standard from what the user told you. "
    "Without `standard`, the trainer writes it from the description, the spec and the challenges, "
    "and from `knowledge` if you pass it: what the user and their project know about the task. "
    "That needs challenges, and the call waits for the trainer, which can take a minute or two. "
    "The new standard takes the place of the earlier one, and nothing else is removed. "
    "Show the saved standard to the user, so they can check that it judges as they would. Only a draft can be changed."
)

READ_REVIEW_STANDARD = (
    "Reads the review standard of one service, and who wrote it: the chat side, or the trainer. "
    "The standard is null when the service has none yet. It works in every status."
)

VALIDATE = (
    "Tests the instruction of a draft on its challenges. The worker answers every challenge, one after another, "
    "and each answer is compared with the expected output. "
    "pass_criteria is exact_match, where an answer passes only when it equals the expected output, "
    "or review, where the answers that do not match are then judged by reviewers against the saved review standard. "
    "The draft needs an instruction and challenges, and review needs a saved review standard. "
    "The call waits for the report. A long validation answers with the state running instead: "
    "it then goes on inside the server, and nobody is told when it has finished, "
    "so read the report with read-validation-report when the user asks. "
    "A validation cannot be stopped early, and while it runs the service can only be read and used. "
    "The new report takes the place of the earlier one."
)

READ_VALIDATION_REPORT = (
    "Reads the validation report of one service, which is the outcome of its latest validate call. "
    "Its state says which of four answers this is. "
    "finished: the pass criteria, the instruction that was tested, the digest with the pass count, "
    "and for each challenge the expected output, the worker's answer, whether it passed and why. "
    "running: since when, and how many reviewer batches are done. "
    "stopped: why it stopped. A stopped validation has no results. "
    "no_validation_report: the service has not been validated. It works in every status."
)

POLL_STEERING = (
    "Reads how one prompt-steering run is going, by the number of the run. "
    "Only the steering progress view calls it, every few seconds, until the run has ended."
)

STEERING = (
    "Starts a prompt-steering run on a draft and answers at once. It does not wait for the run. "
    "It opens the steering progress view in the conversation, which follows the run by itself. "
    "In a run, the trainer writes an instruction, the instruction is tested on every challenge, "
    "and the trainer diagnoses the result, round after round, until every challenge passes or the round limit is used up. "
    "The draft then keeps the instruction that passed the most challenges, counting the one it had before the run. "
    "pass_criteria is exact_match or review. In review mode, if no review standard is saved, the trainer writes one first. "
    "round_limit is how many rounds the run may take, 3 when left out. "
    "knowledge carries what the user and their project know about the task to the trainer: "
    "what the service is for, definitions and rules, edge cases, what a good result looks like. Pass it whenever you have it. "
    "The draft needs challenges. One steering run goes at a time on the whole server, so a run may wait its turn. "
    "While the run goes, the service can only be read and used. "
    "A run takes minutes and costs Claude API calls. Read how it is going, and how it ended, with read-steering-report. "
    "A run that the user no longer wants can be stopped with stop-steering. "
    "When the run has ended, the view tells you so in the background. "
    "Its button, Explain this result, posts that question into the chat: "
    "read the report then, and explain the result in plain words."
)

STOP_STEERING = (
    "Stops the prompt-steering run that is going on a draft, or that waits its turn. Call it when the user asks to stop the run. "
    "The run ends at once, with the ending stopped: the call that is going is cut, and a round that is not finished does not count. "
    "The draft keeps the instruction of the best finished round, if one passed more challenges than the instruction "
    "the draft had before the run. Otherwise the draft gets that earlier instruction back, and kept_round is null. "
    "A stopped run cannot be taken up again: a new run starts from round 1. "
    "The answer is the state of the run, as read-steering-report gives it without round. "
    "Every finished round stays in the steering report, with its instruction. "
    "When no run is going on the service, nothing is changed, and the answer says how its last run ended."
)

READ_STEERING_REPORT = (
    "Reads the steering report of one service, which is its latest prompt-steering run. "
    "Without round: the state of the run (waiting, running or ended), what it is doing now, "
    "the ending (nothing_to_do, all_passed, round_limit_reached, no_improvement, stopped or failed), "
    "why it failed if it did, "
    "the round limit, the pass count of the baseline and of each round, the best round, the round whose instruction "
    "the draft kept, and the knowledge and the review standard used. A kept_round of null means the draft has "
    "the instruction it had before the run. "
    "With round: that round's instruction, its results and the trainer's diagnosis. "
    "Round 0 is the baseline: the instruction the draft had before the run, and its results. "
    "Any instruction in the report can be put back with write-instruction. It works in every status."
)

CALL_SERVICE = (
    "Uses a service once: sends it one request and returns its response, with the status of the service. "
    "The request must have the fields of the service's request, which read-spec shows. "
    "It works for a drafted and for a released service, and it changes nothing. "
    "When the worker model cannot be reached or gives no usable answer, the answer says which of the two it was. "
    "The user can make the same call without you, over plain HTTP, with cURL, Postman or a script: "
    "POST http://localhost:8765/services/<full name of the service>, with the header Content-Type: application/json "
    "and the request itself as the JSON body, not wrapped in anything. "
    "For example: curl -s http://localhost:8765/services/invoice-extract@finance.1.0 "
    "-H \"Content-Type: application/json\" -d '{\"text\": \"Invoice 42, total 100 THB\"}'. "
    "The answer is JSON with `service`, `status` and `response`. "
    "A refusal or a failure comes with a status code from 400 to 503, and says what is the case, why, and the next step. "
    "When the user asks for such a command or script, call read-spec first and write a request that fits the service. "
    "localhost:8765 is the user's own port-forward to the server: use another port only if the user says they forward another one. "
    "The command works on the user's computer only. Your own sandbox cannot reach the server, so do not run it there: "
    "give it to the user to run, and use this tool when you want to try the service yourself."
)

SERVICE_TRANSITION = (
    "Releases, retires or deletes one service. None of the three can be undone. "
    "release: a draft becomes released. It is then read-only: it can be read, used and retired. "
    "retire: a released service becomes retired. It can then only be read. "
    "delete: removes a draft, with its challenges, its validation report and its steering run. "
    "Only a draft can be released or deleted, and only a released service can be retired. "
    "Check the status with list-services or read-spec first, and call this tool only when the user asked for the action."
)


def answer(call: str, outcome: dict | Refusal | Failure, logged: bool = True) -> CallToolResult:
    if isinstance(outcome, Refusal):
        log.info("%s refused: %s", call, outcome.check)
        return did_not_go_ahead(outcome)
    if isinstance(outcome, Failure):
        log.info("%s failed: %s", call, outcome.failure)
        return did_not_go_ahead(outcome)
    if logged:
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


def words_about_a_proposal(proposed: dict) -> str:
    proposal = proposed["proposal"]
    saved = proposed["saved_spec"]
    kind = "a new service" if saved is None else "a change to the draft"
    words = [
        f"The spec of `{proposal['service_name']}` is proposed as {kind}, and the schema UI shows it.",
        "It is not saved yet. Nothing is saved until the user presses Save schema in the view.",
    ]
    changes = saved is not None and (
        proposal["request_schema"] != saved["request_schema"] or proposal["response_schema"] != saved["response_schema"]
    )
    if changes and proposed["challenges"] > 0:
        words.append(
            f"Saving it clears the draft's {proposed['challenges']} challenges, "
            "with the validation report and the steering report. The view asks the user to agree first."
        )
    words.append("Ask the user to check the fields and to press Save schema.")
    return " ".join(words)


def answer_with_a_view(call: str, outcome: dict | Refusal, words: str, ask_every_seconds: float) -> CallToolResult:
    if isinstance(outcome, Refusal):
        return answer(call, outcome)
    log.info("%s done", call)
    return CallToolResult(
        content=[TextContent(type="text", text=words)],
        structured_content={**outcome, "ask_every_seconds": ask_every_seconds},
    )


def words_about_a_started_run(report: dict) -> str:
    criteria = report["pass_criteria"].replace("_", " ")
    return (
        f"Prompt-steering is started on `{report['name']}`: pass criteria {criteria}, "
        f"round limit {report['round_limit']}, {report['challenges']} challenges. "
        "The steering progress view shows the run and follows it by itself. "
        "The run begins as soon as no other run is going, and it takes minutes. "
        "Tell the user that they can carry on in the chat. "
        "Read how it is going, and how it ended, with read-steering-report."
    )


def register_view_tools(apps: Apps, operations: Operations, ask_every_seconds: float) -> None:
    @apps.tool(
        resource_uri=SCHEMA_UI,
        meta={"ui/resourceUri": SCHEMA_UI},
        name="write-spec",
        description=WRITE_SPEC,
        annotations=PROPOSES,
    )
    async def write_spec(
        name: ServiceName,
        request_schema: JsonSchema,
        response_schema: JsonSchema,
        request_order: OrderOfTheRequest,
        response_order: OrderOfTheResponse,
        description: Annotated[
            str | None,
            Field(description="What the service does, in a sentence or two. Left out, a draft keeps its description."),
        ] = None,
    ) -> CallToolResult:
        outcome = operations.write_spec(name, description, request_schema, response_schema, request_order, response_order)
        words = "" if isinstance(outcome, Refusal) else words_about_a_proposal(outcome)
        return answer_with_a_view("write-spec", outcome, words, ask_every_seconds)

    @apps.tool(
        resource_uri=SCHEMA_UI,
        visibility=["app"],
        meta={"ui/resourceUri": SCHEMA_UI},
        name="save-schema",
        description=SAVE_SCHEMA,
        annotations=CHANGES_THINGS,
    )
    async def save_schema(
        ctx: Context,
        proposal_id: Annotated[int, Field(description="The number of the proposal that the view shows.")],
        request_schema: JsonSchema,
        response_schema: JsonSchema,
        clear_challenges: Annotated[
            bool,
            Field(description="True when the user ticked the box that agrees to clear the challenges."),
        ] = False,
        request_order: OrderOfTheRequest | None = None,
        response_order: OrderOfTheResponse | None = None,
    ) -> CallToolResult:
        teammate = (ctx.headers or {}).get(TEAMMATE_HEADER, "")
        outcome = operations.save_schema(
            proposal_id, request_schema, response_schema, clear_challenges, teammate, request_order, response_order
        )
        return answer("save-schema", outcome)

    @apps.tool(
        resource_uri=SCHEMA_UI,
        visibility=["app"],
        meta={"ui/resourceUri": SCHEMA_UI},
        name="sync-proposal",
        description=SYNC_PROPOSAL,
        annotations=PROPOSES,
    )
    async def sync_proposal(
        proposal_id: Annotated[int, Field(description="The number of the proposal that the view shows.")],
        unsaved_edits: Annotated[
            dict[str, Any] | None,
            Field(description="What the user changed in the view and did not save. Left out, the call only asks for the state."),
        ] = None,
    ) -> CallToolResult:
        outcome = operations.sync_proposal(proposal_id, unsaved_edits)
        return answer("sync-proposal", outcome, logged=unsaved_edits is not None)

    @apps.tool(
        resource_uri=STEERING_PROGRESS,
        meta={"ui/resourceUri": STEERING_PROGRESS},
        name="steering",
        description=STEERING,
        annotations=CHANGES_THINGS,
    )
    async def steering(
        name: ServiceName,
        pass_criteria: Annotated[Literal["exact_match", "review"], Field(description="How an answer is judged.")],
        round_limit: Annotated[int | None, Field(ge=1, description="The most rounds the run may take. 3 when left out.")] = None,
        knowledge: Annotated[
            str | None,
            Field(description="What the user and their project know about the task, for the trainer."),
        ] = None,
    ) -> CallToolResult:
        outcome = operations.steering(name, pass_criteria, round_limit, knowledge)
        words = "" if isinstance(outcome, Refusal) else words_about_a_started_run(outcome)
        return answer_with_a_view(f"steering {pass_criteria}", outcome, words, ask_every_seconds)

    @apps.tool(
        resource_uri=STEERING_PROGRESS,
        visibility=["app"],
        meta={"ui/resourceUri": STEERING_PROGRESS},
        name="poll-steering",
        description=POLL_STEERING,
        annotations=ONLY_READS,
    )
    async def poll_steering(
        run_id: Annotated[int, Field(description="The number of the run that the view shows.")],
        name: ServiceName,
    ) -> CallToolResult:
        return answer("poll-steering", operations.poll_steering(run_id, name), logged=False)


def register_tools(mcp: MCPServer, operations: Operations) -> None:
    @mcp.tool(name="list-services", description=LIST_SERVICES, annotations=ONLY_READS)
    async def list_services() -> CallToolResult:
        return answer("list-services", operations.list_services())

    @mcp.tool(name="read-spec", description=READ_SPEC, annotations=ONLY_READS)
    async def read_spec(name: ServiceName) -> CallToolResult:
        return answer("read-spec", operations.read_spec(name))

    @mcp.tool(name="write-instruction", description=WRITE_INSTRUCTION, annotations=CHANGES_THINGS)
    async def write_instruction(
        name: ServiceName,
        instruction: Annotated[str, Field(min_length=1, description="The full text of the instruction.")],
    ) -> CallToolResult:
        return answer("write-instruction", operations.write_instruction(name, instruction))

    @mcp.tool(name="read-instruction", description=READ_INSTRUCTION, annotations=ONLY_READS)
    async def read_instruction(name: ServiceName) -> CallToolResult:
        return answer("read-instruction", operations.read_instruction(name))

    @mcp.tool(name="import-challenges", description=IMPORT_CHALLENGES, annotations=CHANGES_THINGS)
    async def import_challenges(
        name: ServiceName,
        rows: Annotated[
            list[dict[str, Any]],
            Field(description="The challenges, in order. Each row is an object with `input` and `expected_output`."),
        ],
    ) -> CallToolResult:
        return answer("import-challenges", operations.import_challenges(name, rows))

    @mcp.tool(name="read-challenges", description=READ_CHALLENGES, annotations=ONLY_READS)
    async def read_challenges(name: ServiceName) -> CallToolResult:
        return answer("read-challenges", operations.read_challenges(name))

    @mcp.tool(name="write-review-standard", description=WRITE_REVIEW_STANDARD, annotations=CHANGES_THINGS)
    async def write_review_standard(
        name: ServiceName,
        standard: Annotated[
            str | None,
            Field(min_length=1, description="The review standard, as the user wants it. Leave it out to let the trainer write it."),
        ] = None,
        knowledge: Annotated[
            str | None,
            Field(description="What the user and their project know about the task. Only used when the trainer writes."),
        ] = None,
    ) -> CallToolResult:
        outcome = await operations.write_review_standard(name, standard, knowledge)
        return answer("write-review-standard", outcome)

    @mcp.tool(name="read-review-standard", description=READ_REVIEW_STANDARD, annotations=ONLY_READS)
    async def read_review_standard(name: ServiceName) -> CallToolResult:
        return answer("read-review-standard", operations.read_review_standard(name))

    @mcp.tool(name="validate", description=VALIDATE, annotations=CHANGES_THINGS)
    async def validate(
        name: ServiceName,
        pass_criteria: Annotated[Literal["exact_match", "review"], Field(description="How an answer is judged.")],
    ) -> CallToolResult:
        return answer(f"validate {pass_criteria}", await operations.validate(name, pass_criteria))

    @mcp.tool(name="read-validation-report", description=READ_VALIDATION_REPORT, annotations=ONLY_READS)
    async def read_validation_report(name: ServiceName) -> CallToolResult:
        return answer("read-validation-report", operations.read_validation_report(name))

    @mcp.tool(name="read-steering-report", description=READ_STEERING_REPORT, annotations=ONLY_READS)
    async def read_steering_report(
        name: ServiceName,
        round: Annotated[
            int | None,
            Field(ge=0, description="A round of the run, to read its instruction, results and diagnosis. 0 is the baseline."),
        ] = None,
    ) -> CallToolResult:
        return answer("read-steering-report", operations.read_steering_report(name, round))

    @mcp.tool(name="stop-steering", description=STOP_STEERING, annotations=CHANGES_THINGS)
    async def stop_steering(name: ServiceName) -> CallToolResult:
        return answer("stop-steering", await operations.stop_steering(name))

    @mcp.tool(name="call-service", description=CALL_SERVICE, annotations=ONLY_READS)
    async def call_service(
        name: ServiceName,
        request: Annotated[dict[str, Any], Field(description="The request, as a JSON object with the fields of the service's request.")],
    ) -> CallToolResult:
        return answer("call-service", await operations.call_service(name, request))

    @mcp.tool(name="service-transition", description=SERVICE_TRANSITION, annotations=CHANGES_THINGS)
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
