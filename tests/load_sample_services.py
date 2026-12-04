import json
from pathlib import Path

from service_builder.settings import read_settings
from service_builder.store import Store

SAMPLES = Path(__file__).parent / "sample_services.json"


def load_sample_services(store: Store) -> None:
    for sample in json.loads(SAMPLES.read_text()):
        store.delete_service(sample["name"])
        store.create_service(
            name=sample["name"],
            description=sample["description"],
            request_schema=sample["request_schema"],
            response_schema=sample["response_schema"],
            created_by=sample["created_by"],
        )
        store.set_status(sample["name"], sample["status"])


def main() -> None:
    settings = read_settings()
    store = Store(settings.database)
    load_sample_services(store)
    for service in store.list_services():
        print(f"{service['status']:9s} {service['name']}")


if __name__ == "__main__":
    main()
