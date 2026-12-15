import re

from service_builder.server_log import log_files
from service_builder.settings import read_settings

DOLLARS_FOR_A_MILLION_TOKENS = {
    "claude-fable-5-2": {"in": 8.00, "read from the cache": 0.20, "out": 40.00},
    "claude-opus-5-5": {"in": 4.00, "read from the cache": 0.20, "out": 20.00},
    "claude-sonnet-5-5": {"in": 2.00, "read from the cache": 0.10, "out": 10.00},
    "claude-haiku-5-5": {"in": 0.10, "read from the cache": 0.01, "out": 0.50},
}
WRITTEN_TO_THE_CACHE_COSTS_TIMES = 2

ONE_CALL = re.compile(
    r"(trainer|reviewer) on (\S+): (\d+) tokens in, "
    r"(?:(\d+) more written to the cache, (\d+) more read from the cache, )?(\d+) tokens out"
)


def dollars(model: str, tokens_in: int, written: int, read: int, tokens_out: int) -> float:
    price = DOLLARS_FOR_A_MILLION_TOKENS[model]
    return (
        tokens_in * price["in"]
        + written * price["in"] * WRITTEN_TO_THE_CACHE_COSTS_TIMES
        + read * price["read from the cache"]
        + tokens_out * price["out"]
    ) / 1_000_000


def main() -> None:
    log_file = read_settings().log_file
    totals = {}
    lines = [line for file in log_files(log_file) for line in file.read_text().splitlines()]
    for line in lines:
        found = ONE_CALL.search(line)
        if found is None:
            continue
        role, model = found.group(1), found.group(2)
        counted = [int(number or 0) for number in found.groups()[2:]]
        calls, sums = totals.get((role, model), (0, [0, 0, 0, 0]))
        totals[(role, model)] = (calls + 1, [one + other for one, other in zip(sums, counted)])

    all_dollars = 0.0
    for (role, model), (calls, (tokens_in, written, read, tokens_out)) in sorted(totals.items()):
        line = (
            f"{role:9s} {model:20s} {calls:5d} calls {tokens_in:9d} tokens in "
            f"{written:9d} written to the cache {read:9d} read from the cache {tokens_out:9d} tokens out"
        )
        if model in DOLLARS_FOR_A_MILLION_TOKENS:
            cost = dollars(model, tokens_in, written, read, tokens_out)
            all_dollars += cost
            line += f"   about ${cost:.2f}"
        print(line)
    print(f"all calls in {log_file} and the old logs still kept: about ${all_dollars:.2f}")


if __name__ == "__main__":
    main()
