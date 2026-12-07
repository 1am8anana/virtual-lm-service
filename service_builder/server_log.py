from logging import Handler
from logging.handlers import RotatingFileHandler
from pathlib import Path

BYTES_IN_A_MEGABYTE = 1024 * 1024


def log_file_handler(log_file: Path, megabytes: float, old_logs_kept: int) -> Handler:
    return RotatingFileHandler(log_file, maxBytes=int(megabytes * BYTES_IN_A_MEGABYTE), backupCount=old_logs_kept)


def number_of(old_log: Path) -> int:
    return int(old_log.suffix[1:])


def log_files(log_file: Path) -> list[Path]:
    old_logs = [file for file in log_file.parent.glob(log_file.name + ".*") if file.suffix[1:].isdigit()]
    newest = [log_file] if log_file.exists() else []
    return sorted(old_logs, key=number_of, reverse=True) + newest
