from service_builder import validation
from service_builder.store import Store

NO_STEERING_RUN = "no_steering_run"
REPLACED = "replaced"
A_NEWER_RUN = "a_newer_run"
THE_CHALLENGES_CHANGED = "the_challenges_changed"
THE_SERVICE_WAS_DELETED = "the_service_was_deleted"
NO_SUCH_ROUND = "no_such_round"
NO_BASELINE = "no_baseline"

WAITING = "waiting"
WRITING_THE_REVIEW_STANDARD = "writing_the_review_standard"
CHECKING_THE_CURRENT_INSTRUCTION = "checking_the_current_instruction"
IN_A_ROUND = "in_a_round"
ENDED = "ended"

RESULT_FIELDS = ("passed", "total")


def pass_count(one_validation: dict | None) -> dict | None:
    if one_validation is None or one_validation["state"] != "finished":
        return None
    return {field: one_validation["digest"][field] for field in RESULT_FIELDS}


def what_the_run_is_doing(run: dict, rounds: list[dict], going: dict | None) -> dict:
    now = {"phase": ENDED, "round": None, "step": None, "batches_done": 0, "batches_total": 0}
    if going is not None:
        now["batches_done"] = going["batches_done"]
        now["batches_total"] = going["batches_total"]
    if run["state"] == "ended":
        return now
    if run["state"] == "waiting":
        now["phase"] = WAITING
        return now
    if rounds:
        now["phase"] = IN_A_ROUND
        now["round"] = rounds[-1]["number"]
        now["step"] = rounds[-1]["step"]
        return now
    if run["pass_criteria"] == validation.REVIEW and run["review_standard_used"] is None:
        now["phase"] = WRITING_THE_REVIEW_STANDARD
        return now
    if run["starting_instruction"]:
        now["phase"] = CHECKING_THE_CURRENT_INSTRUCTION
        return now
    now["phase"] = IN_A_ROUND
    now["round"] = 1
    now["step"] = 1
    return now


def best_round_so_far(baseline: dict | None, counts: list[dict]) -> int | None:
    best = None
    most = -1 if baseline is None else baseline["passed"]
    for count in counts:
        if count["passed"] is not None and count["passed"] > most:
            best = count["number"]
            most = count["passed"]
    return best


def challenges_with_a_gap(validations: list[dict]) -> int:
    numbers = set()
    for one_validation in validations:
        if one_validation is not None and one_validation["state"] == "finished":
            numbers.update(gap["number"] for gap in one_validation["digest"]["standard_gaps"])
    return len(numbers)


def the_run(store: Store, run: dict) -> dict:
    rounds = store.read_rounds(run["id"])
    baseline = store.read_validation(validation.BASELINE_OF_RUN, run["id"])
    of_rounds = [store.read_validation(validation.VALIDATION_OF_ROUND, one["id"]) for one in rounds]
    everything = [baseline] + of_rounds
    going = next((one for one in everything if one is not None and one["state"] == "running"), None)
    counts = []
    for one, its_validation in zip(rounds, of_rounds):
        count = pass_count(its_validation) or {"passed": None, "total": None}
        counts.append({"number": one["number"], "step": one["step"], **count})
    return {
        "name": run["service_name"],
        "run_id": run["id"],
        "state": run["state"],
        "ending": run["ending"],
        "failed_because": run["failed_because"],
        "pass_criteria": run["pass_criteria"],
        "round_limit": run["round_limit"],
        "challenges": store.count_challenges(run["service_name"]),
        "knowledge": run["knowledge"],
        "review_standard_used": run["review_standard_used"],
        "started_at": run["started_at"],
        "starts_from_an_instruction": bool(run["starting_instruction"]),
        "now": what_the_run_is_doing(run, rounds, going),
        "baseline": pass_count(baseline),
        "rounds": counts,
        "rounds_used": len(rounds),
        "best_round": best_round_so_far(pass_count(baseline), counts),
        "kept_round": run["kept_round"],
        "challenges_the_standard_did_not_cover": challenges_with_a_gap(everything),
    }


def why_a_run_is_gone(store: Store, name: str) -> str:
    if store.read_service(name) is None:
        return THE_SERVICE_WAS_DELETED
    if store.read_steering_run(name) is not None:
        return A_NEWER_RUN
    return THE_CHALLENGES_CHANGED


def a_run_that_is_gone(store: Store, run_id: int, name: str) -> dict:
    return {"name": name, "run_id": run_id, "state": REPLACED, "replaced_because": why_a_run_is_gone(store, name)}


def the_baseline(store: Store, run: dict) -> dict:
    answer = {"name": run["service_name"], "run_id": run["id"], "round": 0}
    baseline = store.read_validation(validation.BASELINE_OF_RUN, run["id"])
    if baseline is None:
        answer["state"] = NO_BASELINE
        return answer
    answer["instruction"] = run["starting_instruction"]
    answer["instruction_written_by"] = run["starting_written_by"]
    answer["state"] = baseline["state"]
    answer["digest"] = baseline["digest"]
    answer["results"] = baseline["results"]
    return answer


def one_round(store: Store, run: dict, number: int) -> dict:
    answer = {"name": run["service_name"], "run_id": run["id"], "round": number}
    if number == 0:
        return the_baseline(store, run)
    found = [one for one in store.read_rounds(run["id"]) if one["number"] == number]
    if not found:
        answer["state"] = NO_SUCH_ROUND
        answer["rounds_used"] = len(store.read_rounds(run["id"]))
        return answer
    its_validation = store.read_validation(validation.VALIDATION_OF_ROUND, found[0]["id"])
    answer["step"] = found[0]["step"]
    answer["instruction"] = found[0]["instruction"]
    answer["diagnosis"] = found[0]["diagnosis"]
    answer["digest"] = None if its_validation is None else its_validation["digest"]
    answer["results"] = [] if its_validation is None else its_validation["results"]
    return answer
