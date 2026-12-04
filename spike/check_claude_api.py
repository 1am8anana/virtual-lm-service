import json
import os
import time
from pathlib import Path

import anthropic

MODEL = os.environ.get("VAS_CLAUDE_MODEL", "claude-opus-5-5")
TIME_LIMIT_SECONDS = 110.0
SCHEMA = json.loads((Path(__file__).parent / "reviewer-response.schema.json").read_text())

RULES = """You are a reviewer. Judge each challenge against the review standard.
Judge by the review standard only. Be neither stricter nor looser than it.
Judge only the fields that differ.
Judge each challenge on its own.
Where the standard is silent, accept a difference only if the meaning and the facts are the same as expected, and say what was missing in standard_gap."""

BATCH = {
    "review_standard": "The summary must hold every fact of the expected summary. Different wording is accepted.",
    "response_fields": {"summary": "Text. One sentence that says what the customer reports."},
    "challenges": [
        {
            "challenge": 1,
            "input": {"body": "I was billed twice for my November subscription. Please refund one."},
            "expected_output": {"summary": "The customer was charged twice in November and asks for a refund."},
            "worker_result": {"summary": "Duplicate November charge, the customer requests a refund."},
            "fields_that_differ": ["summary"],
        },
        {
            "challenge": 2,
            "input": {"body": "After I reset my password I am locked out of my account."},
            "expected_output": {"summary": "The customer is locked out after a password reset."},
            "worker_result": {"summary": "The customer cannot log in."},
            "fields_that_differ": ["summary"],
        },
    ],
}


def ask_reviewer() -> anthropic.types.Message:
    client = anthropic.Anthropic(timeout=TIME_LIMIT_SECONDS, max_retries=0)
    return client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=RULES,
        messages=[{"role": "user", "content": json.dumps(BATCH, indent=2)}],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
    )


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("NOT OK: ANTHROPIC_API_KEY is not set in this shell.")
        return
    print(f"Calling the Claude API with the model {MODEL} ...")
    began = time.monotonic()
    try:
        message = ask_reviewer()
    except anthropic.AuthenticationError:
        print("NOT OK: the Claude API refused the key. Check ANTHROPIC_API_KEY in this shell.")
        return
    except anthropic.APITimeoutError:
        print(f"NOT OK: no answer within {TIME_LIMIT_SECONDS:.0f} seconds.")
        return
    except anthropic.APIConnectionError as error:
        print(f"NOT OK: the Claude API could not be reached: {error}")
        return
    except anthropic.APIStatusError as error:
        print(f"NOT OK: the Claude API answered with status {error.status_code}: {error.message}")
        return
    except anthropic.AnthropicError as error:
        print(f"NOT OK: {error}")
        return

    seconds = time.monotonic() - began
    print(f"Answered in {seconds:.1f} seconds. It ended with: {message.stop_reason}")
    print(f"Tokens: {message.usage.input_tokens} in, {message.usage.output_tokens} out")
    if message.stop_reason != "end_turn":
        print("NOT OK: the call did not end normally, so the answer is not read.")
        return

    text = next(block.text for block in message.content if block.type == "text")
    print(json.dumps(json.loads(text), indent=2))
    print("OK: the server reached the Claude API and got a structured answer.")


if __name__ == "__main__":
    main()
