import csv
import json
import time
from pathlib import Path

import httpx2
from jsonschema import Draft202012Validator

WORKER = "http://127.0.0.1:8081"
TIME_LIMIT_SECONDS = 120.0
KIT = Path(__file__).parent.parent / "virtual-api-service-build-kit"
FEATURE_TESTS = json.loads((KIT / "worker-endpoint/sample-data/schema-feature-tests.json").read_text())
INSTRUCTIONS = json.loads((KIT / "worker-endpoint/sample-data/instructions.json").read_text())
SERVICE = json.loads((KIT / "sample-data/service-example.json").read_text())
CHALLENGES = KIT / "sample-data/challenges.csv"


def shape_a(schema: dict) -> dict:
    return {"response_format": {"type": "json_schema", "json_schema": {"name": "response", "strict": True, "schema": schema}}}


def shape_b(schema: dict) -> dict:
    return {"response_format": {"type": "json_object", "schema": schema}}


def shape_c(schema: dict) -> dict:
    return {"json_schema": schema}


def ask(system: str, user: str, schema_part: dict) -> dict:
    body = {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0,
        "max_tokens": 1024,
    }
    body.update(schema_part)
    began = time.monotonic()
    reply = httpx2.post(f"{WORKER}/v1/chat/completions", json=body, timeout=TIME_LIMIT_SECONDS)
    seconds = time.monotonic() - began
    if reply.status_code != 200:
        return {"error": f"status {reply.status_code}: {reply.text[:200]}", "seconds": seconds}
    data = reply.json()
    choice = data["choices"][0]
    return {
        "text": choice["message"].get("content") or "",
        "reasoning": choice["message"].get("reasoning_content") or "",
        "finish": choice["finish_reason"],
        "seconds": seconds,
        "timings": data.get("timings", {}),
    }


def judge(answer: dict, schema: dict) -> str:
    if "error" in answer:
        return answer["error"]
    if answer["finish"] != "stop":
        return f"cut off ({answer['finish']})"
    try:
        value = json.loads(answer["text"])
    except json.JSONDecodeError:
        return "not JSON"
    problems = [error.message for error in Draft202012Validator(schema).iter_errors(value)]
    if problems:
        return "does not fit: " + "; ".join(problems)[:120]
    return "fits"


def show_server() -> None:
    models = httpx2.get(f"{WORKER}/v1/models", timeout=10).json()
    props = httpx2.get(f"{WORKER}/props", timeout=10).json()
    print("model:", models["data"][0]["id"])
    print("slots:", props.get("total_slots"), "| context per slot:", props.get("default_generation_settings", {}).get("n_ctx"))
    print("build:", props.get("build_info"))


def try_shapes() -> None:
    print("\n== The three ways to pass a schema, with an instruction that names no fields")
    schema = SERVICE["response_schema"]
    request = json.dumps({"subject": "Charged twice this month", "body": "I was billed twice for my November subscription. Please refund one of the charges."})
    shapes = {
        "A response_format json_schema": shape_a(schema),
        "B response_format json_object": shape_b(schema),
        "C top-level json_schema": shape_c(schema),
        "no schema at all": {},
        "A without its schema": {"response_format": {"type": "json_schema"}},
    }
    for name, part in shapes.items():
        answer = ask(INSTRUCTIONS["one_line"]["text"], request, part)
        print(f"{name:32s} {judge(answer, schema):40s} {answer.get('text', '')[:90]!r}")


def try_features() -> None:
    print("\n== The fourteen schema features of the kit")
    for test in FEATURE_TESTS["tests"]:
        answer = ask(FEATURE_TESTS["system"], test["prompt"], shape_a(test["schema"]))
        field_type = test.get("product_field_type") or ""
        print(f"{test['id']} {test['feature'][:34]:34s} {field_type:15s} {judge(answer, test['schema']):28s} {answer.get('text', '')[:80]!r}")


def expected_output(row: dict) -> dict:
    return {
        "category": row["expected_category"],
        "priority": row["expected_priority"],
        "needs_human": row["expected_needs_human"] == "true",
    }


def try_service() -> None:
    print("\n== The sample service on its challenges, by exact match")
    schema = SERVICE["response_schema"]
    rows = list(csv.DictReader(CHALLENGES.open()))
    for name, instruction in INSTRUCTIONS.items():
        if name.startswith("_"):
            continue
        passed = 0
        seconds = []
        speeds = []
        for row in rows:
            request = json.dumps({"subject": row["subject"], "body": row["body"]})
            answer = ask(instruction["text"], request, shape_a(schema))
            seconds.append(answer["seconds"])
            speeds.append(answer.get("timings", {}).get("predicted_per_second", 0))
            if judge(answer, schema) == "fits" and json.loads(answer["text"]) == expected_output(row):
                passed += 1
        print(
            f"{name:22s} passed {passed} of {len(rows)} | "
            f"seconds per answer: {min(seconds):.1f} to {max(seconds):.1f}, mean {sum(seconds) / len(seconds):.1f} | "
            f"{sum(speeds) / len(speeds):.0f} tokens per second written"
        )


def main() -> None:
    show_server()
    try_shapes()
    try_features()
    try_service()


if __name__ == "__main__":
    main()
