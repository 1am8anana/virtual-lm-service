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
    ("released", "every other call"): (
        "A released service is read-only.",
        "Create a new version instead, under a new name.",
    ),
    ("retired", "call-service"): (
        "A retired service can no longer be used.",
        "Use another version of the service, or create a new one.",
    ),
    ("retired", "retire"): (
        "It cannot be retired a second time.",
        "Nothing more can be done with it. It can still be read.",
    ),
    ("retired", "every other call"): (
        "A retired service allows no action.",
        "It can still be read. Create a new version if the service is needed again.",
    ),
}


def check_new_name(call: str, name: str) -> Refusal | None:
    if call != "write-spec":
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


def check_status(call: str, service: dict) -> Refusal | None:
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
        next_step=next_step,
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
        next_step="Import them with `import-challenges`, from an .xlsx or a .csv file.",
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
            return check_new_name(call, name)
        if call in READS:
            return None
        refusal = check_status(call, service)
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
        return None
