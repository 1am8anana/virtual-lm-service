import logging

from scripts import claude_api_cost
from service_builder.server_log import log_file_handler, log_files
from service_builder.settings import Settings

ABOUT_TEN_LINES = 0.001


def write_lines(log_file, count, old_logs_kept):
    handler = log_file_handler(log_file, ABOUT_TEN_LINES, old_logs_kept)
    logger = logging.Logger("a log of its own")
    logger.addHandler(handler)
    for number in range(count):
        logger.warning("line %03d %s", number, "x" * 90)
    handler.close()


def lines_of(files):
    return [line.split()[1] for file in files for line in file.read_text().splitlines()]


def test_a_full_log_file_is_set_aside_and_a_new_one_is_begun(tmp_path):
    log_file = tmp_path / "server.log"
    write_lines(log_file, 25, old_logs_kept=5)
    assert [file.name for file in log_files(log_file)] == ["server.log.2", "server.log.1", "server.log"]
    assert lines_of(log_files(log_file)) == [f"{number:03d}" for number in range(25)]


def test_no_log_file_grows_past_its_size(tmp_path):
    log_file = tmp_path / "server.log"
    write_lines(log_file, 25, old_logs_kept=5)
    assert all(file.stat().st_size <= 1048 for file in log_files(log_file))


def test_only_so_many_old_log_files_are_kept(tmp_path):
    log_file = tmp_path / "server.log"
    write_lines(log_file, 200, old_logs_kept=2)
    assert [file.name for file in log_files(log_file)] == ["server.log.2", "server.log.1", "server.log"]
    kept = lines_of(log_files(log_file))
    assert kept[-1] == "199"
    assert "000" not in kept


def test_the_log_files_are_listed_oldest_first_and_other_files_are_left_out(tmp_path):
    for name in ["server.log", "server.log.1", "server.log.2", "server.log.10", "server.log.bak", "other.log"]:
        (tmp_path / name).write_text("")
    names = [file.name for file in log_files(tmp_path / "server.log")]
    assert names == ["server.log.10", "server.log.2", "server.log.1", "server.log"]


def test_a_log_that_is_not_there_yet_has_no_files(tmp_path):
    assert log_files(tmp_path / "server.log") == []


def test_the_cost_counts_the_calls_in_the_old_log_files_too(tmp_path, monkeypatch, capsys):
    log_file = tmp_path / "server.log"
    (tmp_path / "server.log.1").write_text("trainer on claude-opus-5-5: 1000000 tokens in, 0 tokens out\n")
    log_file.write_text("reviewer on claude-opus-5-5: 0 tokens in, 1000000 tokens out\n")
    monkeypatch.setattr(claude_api_cost, "read_settings", lambda: Settings(log_file=log_file))
    claude_api_cost.main()
    printed = capsys.readouterr().out
    assert "about $4.00" in printed
    assert "about $20.00" in printed
    assert "about $24.00" in printed


def test_the_cost_counts_what_was_written_to_the_cache_twice_and_what_was_read_from_it_cheaply(tmp_path, monkeypatch, capsys):
    log_file = tmp_path / "server.log"
    log_file.write_text(
        "reviewer on claude-opus-5-5: 1000000 tokens in, 1000000 more written to the cache, "
        "1000000 more read from the cache, 1000000 tokens out, 20.0 seconds, ended_normally\n"
        "reviewer on claude-opus-5-5: 1000000 tokens in, 0 tokens out, 20.0 seconds, ended_normally\n"
    )
    monkeypatch.setattr(claude_api_cost, "read_settings", lambda: Settings(log_file=log_file))
    claude_api_cost.main()
    printed = capsys.readouterr().out
    assert "2 calls" in printed
    assert "about $36.20" in printed
