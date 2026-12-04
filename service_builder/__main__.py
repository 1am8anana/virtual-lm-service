import logging

from service_builder.server import build_server, build_worker_client
from service_builder.settings import HOST, read_settings
from service_builder.store import Store


def main() -> None:
    settings = read_settings()
    settings.log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(settings.log_file)],
    )
    server = build_server(settings, Store(settings.database), build_worker_client(settings))
    server.run("streamable-http", host=HOST, port=settings.port, stateless_http=True)


if __name__ == "__main__":
    main()
