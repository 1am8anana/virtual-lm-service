import logging

from service_builder.claude_api_client import ClaudeApiClient
from service_builder.server import build_server, build_worker_client
from service_builder.settings import HOST, read_settings
from service_builder.store import Store
from service_builder.validation import THE_SERVER_RESTARTED


def main() -> None:
    settings = read_settings()
    settings.log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(settings.log_file)],
    )
    store = Store(settings.database)
    cut_off = store.stop_running_validation_reports(THE_SERVER_RESTARTED)
    logging.getLogger("service_builder").info("validation reports that the restart cut off: %s", cut_off)
    claude = ClaudeApiClient(settings.claude_time_limit_seconds)
    server = build_server(settings, store, build_worker_client(settings), claude)
    server.run("streamable-http", host=HOST, port=settings.port, stateless_http=True)


if __name__ == "__main__":
    main()
