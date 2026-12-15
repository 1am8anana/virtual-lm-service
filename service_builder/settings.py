import os
from dataclasses import dataclass
from pathlib import Path

SERVER_NAME = "virtual-api-service"
TEAMMATE_HEADER = "x-teammate"
ENV_FILE = Path(".env")


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8765
    database: Path = Path("data/service-builder.db")
    log_file: Path = Path("data/server.log")
    log_megabytes: float = 5.0
    old_logs_kept: int = 5
    views_folder: Path = Path("views/dist")
    worker_url: str = "http://127.0.0.1:8081"
    worker_slots: int = 1
    worker_time_limit_seconds: float = 60.0
    most_challenges: int = 100
    validate_wait_seconds: float = 180.0
    view_asks_every_seconds: float = 5.0
    trainer_model: str = "claude-opus-5-5"
    reviewer_model: str = "claude-opus-5-5"
    claude_time_limit_seconds: float = 110.0
    claude_most_tokens: int = 16000
    trainer_time_limit_in_a_run_seconds: float = 600.0
    trainer_most_tokens_in_a_run: int = 64000
    most_results_for_one_reviewer: int = 10
    longest_explanation: int = 300
    default_round_limit: int = 3


def load_env_file(path: Path = ENV_FILE) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line == "" or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def read_settings() -> Settings:
    load_env_file()
    defaults = Settings()
    return Settings(
        host=os.environ.get("VAS_HOST", defaults.host),
        port=int(os.environ.get("VAS_PORT", defaults.port)),
        database=Path(os.environ.get("VAS_DATABASE", defaults.database)),
        log_file=Path(os.environ.get("VAS_LOG_FILE", defaults.log_file)),
        log_megabytes=float(os.environ.get("VAS_LOG_MEGABYTES", defaults.log_megabytes)),
        old_logs_kept=int(os.environ.get("VAS_OLD_LOGS_KEPT", defaults.old_logs_kept)),
        views_folder=Path(os.environ.get("VAS_VIEWS_FOLDER", defaults.views_folder)),
        worker_url=os.environ.get("VAS_WORKER_URL", defaults.worker_url),
        worker_slots=int(os.environ.get("VAS_WORKER_SLOTS", defaults.worker_slots)),
        worker_time_limit_seconds=float(
            os.environ.get("VAS_WORKER_TIME_LIMIT_SECONDS", defaults.worker_time_limit_seconds)
        ),
        most_challenges=int(os.environ.get("VAS_MOST_CHALLENGES", defaults.most_challenges)),
        validate_wait_seconds=float(os.environ.get("VAS_VALIDATE_WAIT_SECONDS", defaults.validate_wait_seconds)),
        view_asks_every_seconds=float(os.environ.get("VAS_VIEW_ASKS_EVERY_SECONDS", defaults.view_asks_every_seconds)),
        trainer_model=os.environ.get("VAS_TRAINER_MODEL", defaults.trainer_model),
        reviewer_model=os.environ.get("VAS_REVIEWER_MODEL", defaults.reviewer_model),
        claude_time_limit_seconds=float(
            os.environ.get("VAS_CLAUDE_TIME_LIMIT_SECONDS", defaults.claude_time_limit_seconds)
        ),
        claude_most_tokens=int(os.environ.get("VAS_CLAUDE_MOST_TOKENS", defaults.claude_most_tokens)),
        trainer_time_limit_in_a_run_seconds=float(
            os.environ.get("VAS_TRAINER_TIME_LIMIT_IN_A_RUN_SECONDS", defaults.trainer_time_limit_in_a_run_seconds)
        ),
        trainer_most_tokens_in_a_run=int(
            os.environ.get("VAS_TRAINER_MOST_TOKENS_IN_A_RUN", defaults.trainer_most_tokens_in_a_run)
        ),
        most_results_for_one_reviewer=int(
            os.environ.get("VAS_MOST_RESULTS_FOR_ONE_REVIEWER", defaults.most_results_for_one_reviewer)
        ),
        longest_explanation=int(os.environ.get("VAS_LONGEST_EXPLANATION", defaults.longest_explanation)),
        default_round_limit=int(os.environ.get("VAS_DEFAULT_ROUND_LIMIT", defaults.default_round_limit)),
    )
