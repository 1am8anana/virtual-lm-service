import os
import signal
import subprocess
import sys
import time
import urllib.request

CARD = "the graphics card"
PROCESSOR = "the processor"

PROGRAM = os.environ.get("VAS_WORKER_PROGRAM", "/app/llama-server")
PORT = os.environ.get("LLAMA_ARG_PORT", "8080")
FREE_BELOW_MEGABYTES = int(os.environ.get("VAS_CARD_FREE_BELOW_MEGABYTES", "100"))
LOOK_EVERY_SECONDS = float(os.environ.get("VAS_CARD_LOOK_EVERY_SECONDS", "15"))
QUIET_SECONDS_BEFORE_A_MOVE = float(os.environ.get("VAS_WORKER_QUIET_SECONDS", "600"))
START_SECONDS = float(os.environ.get("VAS_WORKER_START_SECONDS", "900"))
STOP_SECONDS = 30
ASK_THE_CARD = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
DECODED = "llamacpp:n_decode_total"
PROCESSING = "llamacpp:requests_processing"


def say(text: str) -> None:
    print(f"keeper: {text}", flush=True)


def megabytes_in(shown: str) -> int | None:
    lines = shown.split()
    if not lines:
        return None
    try:
        return sum(int(line) for line in lines)
    except ValueError:
        return None


def megabytes_held_on_the_card() -> int | None:
    try:
        shown = subprocess.run(ASK_THE_CARD, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if shown.returncode != 0:
        return None
    return megabytes_in(shown.stdout)


def held_by_others(held: int | None, held_by_the_worker: int) -> int | None:
    if held is None:
        return None
    return held - held_by_the_worker


def right_place(held_by_others: int | None, card_can_be_used: bool) -> str:
    if card_can_be_used and held_by_others is not None and held_by_others < FREE_BELOW_MEGABYTES:
        return CARD
    return PROCESSOR


def why(place: str, held_by_others: int | None, card_can_be_used: bool) -> str:
    if place == CARD:
        return "no other application uses the card"
    if not card_can_be_used:
        return "llama-cpp did not start on the graphics card"
    if held_by_others is None:
        return "no graphics card is in reach"
    return f"other applications hold {held_by_others} MB of the graphics card"


def number_of(name: str, metrics: str | None) -> float:
    for line in (metrics or "").splitlines():
        if line.startswith(name + " "):
            return float(line.split()[1])
    return 0.0


def read(path: str) -> str | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=10) as answer:
            return answer.read().decode()
    except (OSError, ValueError):
        return None


def start(arguments: list[str], place: str) -> subprocess.Popen:
    environment = dict(os.environ)
    if place == CARD:
        arguments = [*arguments, "--gpu-layers", "all"]
    else:
        environment["CUDA_VISIBLE_DEVICES"] = ""
    return subprocess.Popen([PROGRAM, *arguments, "--metrics"], env=environment)


def is_ready(worker: subprocess.Popen) -> bool:
    give_up_at = time.monotonic() + START_SECONDS
    while worker.poll() is None and time.monotonic() < give_up_at:
        if read("/health") is not None:
            return True
        time.sleep(1)
    return False


def stop(worker: subprocess.Popen) -> None:
    worker.terminate()
    try:
        worker.wait(timeout=STOP_SECONDS)
    except subprocess.TimeoutExpired:
        worker.kill()
        worker.wait()


def wait_for_a_move(
    worker: subprocess.Popen, place: str, held_by_the_worker: int, card_can_be_used: bool, last_call: float
) -> tuple[str | None, float]:
    decoded = number_of(DECODED, read("/metrics"))
    while worker.poll() is None:
        time.sleep(LOOK_EVERY_SECONDS)
        metrics = read("/metrics")
        decoded_now = number_of(DECODED, metrics)
        if decoded_now != decoded or number_of(PROCESSING, metrics) > 0:
            last_call = time.monotonic()
        decoded = decoded_now
        others = held_by_others(megabytes_held_on_the_card(), held_by_the_worker)
        wanted = right_place(others, card_can_be_used)
        if wanted != place and time.monotonic() - last_call >= QUIET_SECONDS_BEFORE_A_MOVE:
            say(f"The worker moves to {wanted}: {why(wanted, others, card_can_be_used)}.")
            return wanted, last_call
    return None, last_call


def keep(arguments: list[str]) -> int:
    card_can_be_used = True
    last_call = time.monotonic()
    while True:
        held_before = megabytes_held_on_the_card()
        place = right_place(held_before, card_can_be_used)
        worker = start(arguments, place)
        try:
            if not is_ready(worker):
                if place == PROCESSOR:
                    return worker.poll() or 1
                say("llama-cpp did not start on the graphics card. The card is not tried again.")
                card_can_be_used = False
                continue
            held_by_the_worker = 0
            if place == CARD:
                held_by_the_worker = (megabytes_held_on_the_card() or held_before) - held_before
            say(f"The worker runs on {place}: {why(place, held_before, card_can_be_used)}.")
            wanted, last_call = wait_for_a_move(worker, place, held_by_the_worker, card_can_be_used, last_call)
            if wanted is None:
                return worker.returncode
        finally:
            stop(worker)


def stop_when_told(signal_number, frame) -> None:
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop_when_told)
    sys.exit(keep(sys.argv[1:]))
