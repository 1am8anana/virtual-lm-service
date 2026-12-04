import sqlite3
from datetime import datetime

from service_builder.settings import read_settings


def main() -> None:
    database = read_settings().database
    backups = database.parent / "backups"
    backups.mkdir(parents=True, exist_ok=True)
    target = backups / f"{database.stem}-{datetime.now():%Y%m%d-%H%M%S}.db"
    source = sqlite3.connect(database)
    copy = sqlite3.connect(target)
    source.backup(copy)
    copy.close()
    source.close()
    print(f"backed up to {target}, {target.stat().st_size} bytes")


if __name__ == "__main__":
    main()
