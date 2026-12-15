import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from worker import keeper

KEEPER = Path(keeper.__file__)
THE_WORKER_HOLDS = 1700
ON_THE_CARD = "keeper: The worker runs on the graphics card: no other application uses the card."
ANOTHER_APPLICATION_HOLDS = 5000

A_CARD_TOOL = """#!/bin/sh
cat "$CARD_FILE"
"""

A_LLAMA_CPP = f"""#!{sys.executable}
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

folder = Path(os.environ["STAND_IN_FOLDER"])
on_the_card = "--gpu-layers" in sys.argv
if on_the_card and (folder / "the-card-is-broken").exists():
    sys.exit(3)
if (folder / "llama-cpp-is-broken").exists():
    sys.exit(4)
hidden = os.environ.get("CUDA_VISIBLE_DEVICES") == ""
with (folder / "starts").open("a") as starts:
    starts.write(f"{{os.getpid()}} {{'card' if on_the_card and not hidden else 'processor'}} {{' '.join(sys.argv[1:])}}\\n")
card = Path(os.environ["CARD_FILE"])
if on_the_card:
    card.write_text(str(int(card.read_text()) + {THE_WORKER_HOLDS}))


def give_the_card_back(signal_number, frame):
    if on_the_card:
        card.write_text(str(int(card.read_text()) - {THE_WORKER_HOLDS}))
    sys.exit(0)


signal.signal(signal.SIGTERM, give_the_card_back)


class Answers(BaseHTTPRequestHandler):
    def do_GET(self):
        decoded = (folder / "decoded").read_text()
        text = f"llamacpp:requests_processing 0\\nllamacpp:n_decode_total {{decoded}}\\n"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(text.encode())

    def log_message(self, *arguments):
        pass


HTTPServer(("127.0.0.1", int(os.environ["LLAMA_ARG_PORT"])), Answers).serve_forever()
"""


def a_free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


class StandIns:
    def __init__(self, folder: Path):
        self.folder = folder
        self.card = folder / "card"
        self.keeper = None
        (folder / "decoded").write_text("0")
        for name, text in (("nvidia-smi", A_CARD_TOOL), ("llama-server", A_LLAMA_CPP)):
            program = folder / name
            program.write_text(text)
            program.chmod(0o755)

    def start_the_keeper(self, quiet_seconds: float = 0.3) -> None:
        environment = {
            **os.environ,
            "PATH": f"{self.folder}:{os.environ['PATH']}",
            "CARD_FILE": str(self.card),
            "STAND_IN_FOLDER": str(self.folder),
            "VAS_WORKER_PROGRAM": str(self.folder / "llama-server"),
            "LLAMA_ARG_PORT": str(a_free_port()),
            "VAS_CARD_LOOK_EVERY_SECONDS": "0.1",
            "VAS_WORKER_QUIET_SECONDS": str(quiet_seconds),
            "VAS_WORKER_START_SECONDS": "10",
        }
        with (self.folder / "said").open("w") as said:
            self.keeper = subprocess.Popen(
                [sys.executable, "-u", str(KEEPER), "--model", "a-model.gguf"], env=environment, stdout=said
            )

    def starts(self) -> list[list[str]]:
        file = self.folder / "starts"
        return [line.split() for line in file.read_text().splitlines()] if file.exists() else []

    def places(self) -> list[str]:
        return [start[1] for start in self.starts()]

    def wait_for_places(self, places: list[str]) -> None:
        give_up_at = time.monotonic() + 15
        while self.places() != places and time.monotonic() < give_up_at:
            time.sleep(0.05)
        assert self.places() == places

    def another_application_takes_the_card(self) -> None:
        self.card.write_text(str(int(self.card.read_text()) + ANOTHER_APPLICATION_HOLDS))

    def a_call_is_answered(self) -> None:
        decoded = self.folder / "decoded"
        decoded.write_text(str(int(decoded.read_text()) + 1))

    def said(self) -> str:
        return (self.folder / "said").read_text()

    def wait_until_the_keeper_said(self, text: str) -> None:
        give_up_at = time.monotonic() + 15
        while text not in self.said() and time.monotonic() < give_up_at:
            time.sleep(0.05)
        assert text in self.said()


@pytest.fixture
def stand_ins(tmp_path):
    made = StandIns(tmp_path)
    yield made
    if made.keeper and made.keeper.poll() is None:
        made.keeper.kill()
        made.keeper.wait()
    for start in made.starts():
        try:
            os.kill(int(start[0]), signal.SIGKILL)
        except ProcessLookupError:
            pass


def test_the_card_tool_is_read_as_megabytes_and_several_cards_count_together():
    assert keeper.megabytes_in("1\n") == 1
    assert keeper.megabytes_in("1712\n300\n") == 2012
    assert keeper.megabytes_in("") is None
    assert keeper.megabytes_in("[N/A]\n") is None


def test_what_the_worker_itself_holds_on_the_card_does_not_count():
    assert keeper.held_by_others(1718, 1712) == 6
    assert keeper.held_by_others(6718, 1712) == 5006
    assert keeper.held_by_others(None, 1712) is None


def test_the_card_is_the_right_place_only_while_others_hold_less_than_100_megabytes():
    assert keeper.right_place(1, True) == keeper.CARD
    assert keeper.right_place(99, True) == keeper.CARD
    assert keeper.right_place(100, True) == keeper.PROCESSOR
    assert keeper.right_place(5000, True) == keeper.PROCESSOR


def test_with_no_card_in_reach_or_a_card_that_failed_the_processor_is_the_right_place():
    assert keeper.right_place(None, True) == keeper.PROCESSOR
    assert keeper.right_place(1, False) == keeper.PROCESSOR


def test_the_keeper_says_why_the_worker_is_where_it_is():
    assert keeper.why(keeper.CARD, 1, True) == "no other application uses the card"
    assert keeper.why(keeper.PROCESSOR, 5000, True) == "other applications hold 5000 MB of the graphics card"
    assert keeper.why(keeper.PROCESSOR, None, True) == "no graphics card is in reach"
    assert keeper.why(keeper.PROCESSOR, 1, False) == "llama-cpp did not start on the graphics card"


def test_one_number_is_read_from_what_llama_cpp_counts():
    counted = "llamacpp:requests_processing 1\nllamacpp:n_decode_total 297\n"
    assert keeper.number_of("llamacpp:n_decode_total", counted) == 297
    assert keeper.number_of("llamacpp:requests_processing", counted) == 1
    assert keeper.number_of("llamacpp:n_decode_total", None) == 0


def test_on_a_free_card_llama_cpp_is_started_on_the_card_with_what_the_container_was_given(stand_ins):
    stand_ins.card.write_text("1")
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said(ON_THE_CARD)
    assert stand_ins.places() == ["card"]
    assert stand_ins.starts()[0][2:] == ["--model", "a-model.gguf", "--gpu-layers", "all", "--metrics"]


def test_on_a_card_that_another_application_uses_llama_cpp_is_started_on_the_processor(stand_ins):
    stand_ins.card.write_text(str(ANOTHER_APPLICATION_HOLDS))
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said(
        "keeper: The worker runs on the processor: other applications hold 5000 MB of the graphics card."
    )
    assert stand_ins.places() == ["processor"]
    assert stand_ins.starts()[0][2:] == ["--model", "a-model.gguf", "--metrics"]


def test_with_no_card_in_reach_llama_cpp_is_started_on_the_processor(stand_ins):
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said("keeper: The worker runs on the processor: no graphics card is in reach.")
    assert stand_ins.places() == ["processor"]


def test_the_worker_stays_on_the_card_while_it_is_the_only_one_there(stand_ins):
    stand_ins.card.write_text("1")
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said(ON_THE_CARD)
    time.sleep(1.5)
    assert stand_ins.places() == ["card"]


def test_the_worker_leaves_the_card_when_another_application_comes_and_goes_back_when_it_is_free(stand_ins):
    stand_ins.card.write_text("1")
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said(ON_THE_CARD)

    stand_ins.another_application_takes_the_card()
    stand_ins.wait_until_the_keeper_said(
        "keeper: The worker moves to the processor: other applications hold 5001 MB of the graphics card."
    )
    stand_ins.wait_until_the_keeper_said("keeper: The worker runs on the processor: other applications hold 5001 MB")
    time.sleep(1.5)
    assert stand_ins.places() == ["card", "processor"]

    stand_ins.card.write_text("1")
    stand_ins.wait_until_the_keeper_said(
        "keeper: The worker moves to the graphics card: no other application uses the card."
    )
    stand_ins.wait_for_places(["card", "processor", "card"])


def test_a_worker_that_has_calls_does_not_move_until_it_is_quiet(stand_ins):
    stand_ins.card.write_text("1")
    stand_ins.start_the_keeper(quiet_seconds=1.0)
    stand_ins.wait_until_the_keeper_said(ON_THE_CARD)

    stand_ins.another_application_takes_the_card()
    for _ in range(25):
        stand_ins.a_call_is_answered()
        time.sleep(0.1)
    assert stand_ins.places() == ["card"]

    stand_ins.wait_for_places(["card", "processor"])


def test_the_quiet_time_counts_from_the_last_call_also_over_a_move(stand_ins):
    stand_ins.card.write_text("1")
    stand_ins.start_the_keeper(quiet_seconds=4.0)
    stand_ins.wait_until_the_keeper_said(ON_THE_CARD)
    time.sleep(4.2)

    stand_ins.another_application_takes_the_card()
    stand_ins.wait_until_the_keeper_said("keeper: The worker runs on the processor")
    stand_ins.card.write_text("1")
    free_again = time.monotonic()
    stand_ins.wait_until_the_keeper_said("keeper: The worker moves to the graphics card")

    assert time.monotonic() - free_again < 2.5


def test_a_start_on_the_card_that_fails_is_followed_by_a_start_on_the_processor_and_the_card_is_left(stand_ins):
    stand_ins.card.write_text("1")
    (stand_ins.folder / "the-card-is-broken").write_text("")
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said(
        "keeper: The worker runs on the processor: llama-cpp did not start on the graphics card."
    )
    assert "keeper: llama-cpp did not start on the graphics card. The card is not tried again." in stand_ins.said()
    time.sleep(1.5)
    assert stand_ins.places() == ["processor"]


def test_when_llama_cpp_does_not_start_on_the_processor_the_keeper_ends_with_its_code(stand_ins):
    (stand_ins.folder / "llama-cpp-is-broken").write_text("")
    stand_ins.start_the_keeper()
    assert stand_ins.keeper.wait(timeout=15) == 4


def test_when_llama_cpp_ends_by_itself_the_keeper_ends_too(stand_ins):
    stand_ins.card.write_text("1")
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said(ON_THE_CARD)
    os.kill(int(stand_ins.starts()[0][0]), signal.SIGKILL)
    assert stand_ins.keeper.wait(timeout=15) != 0
    assert stand_ins.places() == ["card"]


def test_a_keeper_that_is_stopped_stops_llama_cpp(stand_ins):
    stand_ins.card.write_text("1")
    stand_ins.start_the_keeper()
    stand_ins.wait_until_the_keeper_said(ON_THE_CARD)
    llama_cpp = int(stand_ins.starts()[0][0])

    stand_ins.keeper.terminate()

    assert stand_ins.keeper.wait(timeout=15) == 0
    with pytest.raises(ProcessLookupError):
        os.kill(llama_cpp, 0)
