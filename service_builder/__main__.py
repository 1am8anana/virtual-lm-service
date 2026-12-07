import logging
from pathlib import Path

from mcp.server.transport_security import TransportSecuritySettings

from service_builder.claude_api_client import ClaudeApiClient
from service_builder.server import build_operations, build_server, build_worker_client
from service_builder.server_log import log_file_handler
from service_builder.settings import read_settings
from service_builder.store import Store


ONLY_THIS_MACHINE = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=["127.0.0.1:*", "localhost:*"],
    allowed_origins=["http://127.0.0.1:*", "http://localhost:*"],
)


def read_view(folder: Path, name: str) -> str:
    file = folder / name
    if not file.exists():
        raise SystemExit(f"The view {file} is not built. Run `npm install` and `npm run build` in views/ first.")
    return file.read_text()


def main() -> None:
    settings = read_settings()
    schema_ui = read_view(settings.views_folder, "schema-ui.html")
    steering_progress = read_view(settings.views_folder, "steering-progress.html")
    settings.log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            log_file_handler(settings.log_file, settings.log_megabytes, settings.old_logs_kept),
        ],
    )
    store = Store(settings.database)
    claude = ClaudeApiClient(settings.claude_time_limit_seconds)
    operations = build_operations(settings, store, build_worker_client(settings), claude)
    logging.getLogger("service_builder").info("after the restart: %s", operations.after_a_restart())
    server = build_server(operations, schema_ui, steering_progress, settings.view_asks_every_seconds)
    server.run(
        "streamable-http",
        host=settings.host,
        port=settings.port,
        stateless_http=True,
        transport_security=ONLY_THIS_MACHINE,
    )


if __name__ == "__main__":
    main()
