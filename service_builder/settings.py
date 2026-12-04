import os
from dataclasses import dataclass
from pathlib import Path

HOST = "127.0.0.1"
SERVER_NAME = "virtual-api-service"
TEAMMATE_HEADER = "x-teammate"


@dataclass(frozen=True)
class Settings:
    port: int = 8765
    database: Path = Path("data/service-builder.db")
    log_file: Path = Path("data/server.log")


def read_settings() -> Settings:
    defaults = Settings()
    return Settings(
        port=int(os.environ.get("VAS_PORT", defaults.port)),
        database=Path(os.environ.get("VAS_DATABASE", defaults.database)),
        log_file=Path(os.environ.get("VAS_LOG_FILE", defaults.log_file)),
    )
