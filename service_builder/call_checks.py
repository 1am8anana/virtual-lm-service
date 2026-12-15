from service_builder import names, schemas
from service_builder.refusal import (
    CALL_CARRIES_SOMETHING_UNACCEPTABLE,
    NAME_DOES_NOT_FIT,
    NO_SUCH_SERVICE,
    RUN_IS_GOING,
    SERVICE_LACKS_SOMETHING,
    STATUS_DOES_NOT_ALLOW,
    Refusal,
)
from service_builder.store import Store

READS = {
    "read-spec",
    "read-instruction",
    "read-challenges",
    "read-review-standard",
    "read-validation-report",
    "read-steering-report",
}
USES = {"call-service"}
NEED_ONLY_THAT_THE_SERVICE_EXISTS = READS | {"stop-steering"}
SPEC_CALLS = {"write-spec", "save-schema"}

STATUS_NEEDED = {
    "call-service": {"drafted", "released"},
    "retire": {"released"},
}
STATUS_NEEDED_BY_EVERY_OTHER_CALL = {"drafted"}

STATUS_IN_WORDS = {
    "drafted": "a draft",
    "released": "released",
    "retired": "retired",
}

WHY_AND_NEXT_STEP = {
    ("drafted", "retire"): (
        "Only a released service can be retired.",
        "Release it first, or delete it.",
    ),
    ("released", "release"): (
        "It cannot be released a second time.",
        "It can be read and used as it is. Retire it when it should no longer be used.",
    ),
    ("released", "delete"): (
        "Only a draft can be deleted, because a released service must stay traceable.",
        "Retire it if it should no longer be used.",
    ),
    ("released", "validate"): (
        "Only a draft can be validated.",
        "Create a new version to work on, such as `{new_version}`.",
    ),
    ("released", "steering"): (
        "Only a draft can be steered.",
        "Create a new version to work on, such as `{new_version}`.",
    ),
    ("released", "every other call"): (
        "A released service is read-only.",
        "Create a new version instead, such as `{new_version}`.",
    ),
    ("retired", "call-service"): (
        "A retired service can no longer be used.",
        "Use another version of the service, or create a new one.",
    ),
    ("retired", "retire"): (
        "It cannot be retired a second time.",
        "Nothing more can be done with it. It can still be read.",
    ),
    ("retired", "delete"): (
        "Only a draft can be deleted, because a retired service must stay traceable.",
        "Nothing more can be done with it. It can still be read.",
    ),
    ("retired", "validate"): (
        "Only a draft can be validated.",
        "Create a new version to work on, such as `{new_version}`.",
    ),
    ("retired", "steering"): (
        "Only a draft can be steered.",
        "Create a new version to work on, such as `{new_version}`.",
    ),
    ("retired", "every other call"): (
        "A retired service allows no action.",
        "It can still be read. If the service is needed again, create a new version, such as `{new_version}`.",
    ),
}


def check_new_name(call: str, name: str) -> Refusal | None:
    if call not in SPEC_CALLS:
        return Refusal(
            check=NO_SUCH_SERVICE,
            what=f"No service is named `{name}`.",
            why="This call needs a service that exists.",
            next_step=(
                "Call `list-services` to see the names of the services. "
                "A new service exists once its spec is saved with the Save schema button."
            ),
        )
    wrong = names.what_is_wrong(name)
    if wrong is None:
        return None
    return Refusal(
        check=NAME_DOES_NOT_FIT,
        what=f"The name `{name}` does not fit the template.",
        why=wrong,
        next_step=f"Choose a name of the form {names.TEMPLATE}.",
    )


def check_status(call: str, service: dict, taken: set[str]) -> Refusal | None:
    status = service["status"]
    if status in STATUS_NEEDED.get(call, STATUS_NEEDED_BY_EVERY_OTHER_CALL):
        return None
    reason = WHY_AND_NEXT_STEP.get((status, call))
    if reason is None:
        reason = WHY_AND_NEXT_STEP[(status, "every other call")]
    why, next_step = reason
    return Refusal(
        check=STATUS_DOES_NOT_ALLOW,
        what=f"`{service['name']}` is {STATUS_IN_WORDS[status]}.",
        why=why,
        next_step=next_step.format(new_version=names.next_free_version(service["name"], taken)),
    )


def run_is_going(name: str) -> Refusal:
    return Refusal(
        check=RUN_IS_GOING,
        what=f"A steering run or a validation is going on `{name}`.",
        why="While a run is going, a service can only be read and used.",
        next_step="Wait until the run has finished, then try again.",
    )


def lacks_an_instruction(service: dict) -> Refusal:
    if service["status"] == "released":
        return Refusal(
            check=SERVICE_LACKS_SOMETHING,
            what=f"`{service['name']}` was released without an instruction.",
            why="A service needs an instruction to answer, and a released service cannot be changed.",
            next_step="Retire it, and create a new version that has an instruction.",
        )
    return Refusal(
        check=SERVICE_LACKS_SOMETHING,
        what=f"`{service['name']}` has no instruction yet.",
        why="A service needs an instruction before it can answer a request.",
        next_step="Write one with `write-instruction`, or let prompt-steering write it with `steering`.",
    )


def lacks_challenges(service: dict) -> Refusal:
    return Refusal(
        check=SERVICE_LACKS_SOMETHING,
        what=f"`{service['name']}` has no challenges yet.",
        why="The challenges are what an instruction is tested on.",
        next_step=(
            "Import them with `import-challenges`. "
            "The user can attach a file with them, or paste them into the chat."
        ),
    )


def lacks_a_review_standard(service: dict) -> Refusal:
    return Refusal(
        check=SERVICE_LACKS_SOMETHING,
        what=f"`{service['name']}` has no review standard yet.",
        why="In review mode, the reviewers judge by the review standard that is saved on the service.",
        next_step=(
            "Save one with `write-review-standard`: with the user's own rules, "
            "or with no text, so that the trainer writes it."
        ),
    )


def check_what_the_service_has(call: str, service: dict, carried: object, challenges: int) -> Refusal | None:
    if call == "call-service" and not service["instruction"]:
        return lacks_an_instruction(service)
    if call == "write-review-standard" and carried is None and challenges == 0:
        return Refusal(
            check=SERVICE_LACKS_SOMETHING,
            what=f"`{service['name']}` has no challenges yet.",
            why="The trainer writes a review standard from the challenges of the service.",
            next_step=(
                "Import them with `import-challenges` first. "
                "Or pass the user's own rules as `standard`, which needs no challenges."
            ),
        )
    if call == "steering" and challenges == 0:
        return lacks_challenges(service)
    if call == "validate":
        if not service["instruction"]:
            return lacks_an_instruction(service)
        if challenges == 0:
            return lacks_challenges(service)
        if carried == "review" and not service["review_standard"]:
            return lacks_a_review_standard(service)
    return None


def check_request(service: dict, request: object) -> Refusal | None:
    problems = schemas.problems(request, service["request_schema"])
    if not problems:
        return None
    return Refusal(
        check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
        what=f"The request does not fit the request of `{service['name']}`.",
        why="; ".join(problems) + ".",
        next_step="Send a request with the fields that `read-spec` shows.",
    )


def row_schema(service: dict) -> dict:
    return {
        "type": "object",
        "properties": {
            "input": service["request_schema"],
            "expected_output": service["response_schema"],
        },
        "required": ["input", "expected_output"],
        "additionalProperties": False,
    }


def check_rows(service: dict, rows: list, most_challenges: int) -> Refusal | None:
    if len(rows) == 0:
        return Refusal(
            check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
            what="The import has no rows.",
            why="An import takes the place of the challenges a service has, so it needs at least one row.",
            next_step="Send at least one row. Nothing was imported.",
        )
    if len(rows) > most_challenges:
        return Refusal(
            check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
            what=f"The import has {len(rows)} rows.",
            why=f"A service holds at most {most_challenges} challenges.",
            next_step=f"Send {most_challenges} rows or fewer. Nothing was imported.",
        )
    schema = row_schema(service)
    unfit = []
    for number, row in enumerate(rows, start=1):
        problems = schemas.problems(row, schema)
        if problems:
            unfit.append(f"Row {number}: " + "; ".join(problems) + ".")
    if not unfit:
        return None
    return Refusal(
        check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
        what=f"{len(unfit)} of the {len(rows)} rows do not fit the request and the response of `{service['name']}`.",
        why=" ".join(unfit),
        next_step=(
            "Nothing was imported. Correct these rows and send every row again. "
            "The server converts no values, so each value must already have the type of its field."
        ),
    )


def check_spec(request_schema: object, response_schema: object) -> Refusal | None:
    wrong = []
    for side, schema in (("request", request_schema), ("response", response_schema)):
        problem = schemas.problem_with_a_schema(schema)
        if problem is not None:
            wrong.append(f"The {side}: {problem}.")
    if not wrong:
        return None
    return Refusal(
        check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
        what="The spec is not two JSON Schemas of an object.",
        why=" ".join(wrong),
        next_step="Send the request and the response each as a JSON Schema of the type object, with its fields under properties.",
    )


def proposal_is_not_open(name: str, state: str) -> Refusal:
    if state == "saved":
        why = "This proposal was saved already."
    else:
        why = f"A newer proposal for `{name}` has taken the place of this one."
    return Refusal(
        check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
        what="This proposal can no longer be saved.",
        why=why,
        next_step="Use the newest view of this service, or ask Claude for a new proposal.",
    )


def no_such_proposal(proposal_id: int) -> Refusal:
    return Refusal(
        check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
        what=f"No proposal has the number {proposal_id}.",
        why="A view saves the proposal that it shows.",
        next_step="Ask Claude for a new proposal.",
    )


def needs_agreement_to_clear(name: str, challenges: int) -> Refusal:
    return Refusal(
        check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
        what=f"Saving this spec changes the request or the response of `{name}`, which has {challenges} challenges.",
        why=(
            "The challenges would no longer fit, so they are removed, "
            "with the validation report and the steering report. That needs the user's agreement."
        ),
        next_step="Tick the box in the view to agree, then press Save schema again. The review standard is kept.",
    )


def check_what_a_spec_call_carries(call: str, service: dict | None, carried: dict, challenges: int) -> Refusal | None:
    if call == "save-schema" and carried["proposal_state"] != "open":
        return proposal_is_not_open(carried["name"], carried["proposal_state"])
    refusal = check_spec(carried["request_schema"], carried["response_schema"])
    if refusal is not None:
        return refusal
    if call != "save-schema" or service is None or challenges == 0:
        return None
    changes = (
        carried["request_schema"] != service["request_schema"]
        or carried["response_schema"] != service["response_schema"]
    )
    if changes and not carried["clear_challenges"]:
        return needs_agreement_to_clear(service["name"], challenges)
    return None


def body_is_not_json() -> Refusal:
    return Refusal(
        check=CALL_CARRIES_SOMETHING_UNACCEPTABLE,
        what="The body of the request is not JSON.",
        why="A service takes its request as JSON.",
        next_step="Send the request as a JSON object, with the header Content-Type: application/json.",
    )


class CallChecks:
    def __init__(self, store: Store, most_challenges: int = 100):
        self.store = store
        self.most_challenges = most_challenges

    def check(self, call: str, name: str, carried: object = None) -> Refusal | None:
        service = self.store.read_service(name)
        if service is None:
            refusal = check_new_name(call, name)
            if refusal is not None:
                return refusal
            return check_what_a_spec_call_carries(call, None, carried, 0)
        if call in NEED_ONLY_THAT_THE_SERVICE_EXISTS:
            return None
        taken = {listed["name"] for listed in self.store.list_services()}
        refusal = check_status(call, service, taken)
        if refusal is not None:
            return refusal
        if self.store.run_going(name) and call not in USES:
            return run_is_going(name)
        challenges = self.store.count_challenges(name)
        refusal = check_what_the_service_has(call, service, carried, challenges)
        if refusal is not None:
            return refusal
        if call == "call-service":
            return check_request(service, carried)
        if call == "import-challenges":
            return check_rows(service, carried, self.most_challenges)
        if call in SPEC_CALLS:
            return check_what_a_spec_call_carries(call, service, carried, challenges)
        return None
