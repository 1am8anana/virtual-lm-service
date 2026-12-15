import re

from service_builder.server_log import log_files
from service_builder.settings import read_settings

DOLLARS_FOR_A_MILLION_TOKENS = {
    "claude-fable-5-2": (8.00, 40.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

ONE_CALL = re.compile(r"(trainer|reviewer) on (\S+): (\d+) tokens in, (\d+) tokens out")


def main() -> None:
    log_file = read_settings().log_file
    totals = {}
    lines = [line for file in log_files(log_file) for line in file.read_text().splitlines()]
    for line in lines:
        found = ONE_CALL.search(line)
        if found is None:
            continue
        role, model, tokens_in, tokens_out = found.groups()
        calls, sum_in, sum_out = totals.get((role, model), (0, 0, 0))
        totals[(role, model)] = (calls + 1, sum_in + int(tokens_in), sum_out + int(tokens_out))

    all_dollars = 0.0
    for (role, model), (calls, sum_in, sum_out) in sorted(totals.items()):
        line = f"{role:9s} {model:20s} {calls:5d} calls {sum_in:9d} tokens in {sum_out:9d} tokens out"
        if model in DOLLARS_FOR_A_MILLION_TOKENS:
            price_in, price_out = DOLLARS_FOR_A_MILLION_TOKENS[model]
            dollars = sum_in / 1_000_000 * price_in + sum_out / 1_000_000 * price_out
            all_dollars += dollars
            line += f"   about ${dollars:.2f}"
        print(line)
    print(f"all calls in {log_file} and the old logs still kept: about ${all_dollars:.2f}")


if __name__ == "__main__":
    main()
