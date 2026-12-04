import asyncio
import logging
from datetime import datetime
from pathlib import Path

from mcp.server.apps import Apps
from mcp.server.mcpserver import Context, MCPServer
from mcp_types import CallToolResult, TextContent
from starlette.requests import Request
from starlette.responses import JSONResponse

HOST = "127.0.0.1"
PORT = 8080
VIEW_URI = "ui://spike/view.html"
HERE = Path(__file__).parent
VIEW_HTML = HERE / "view" / "dist" / "view.html"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler(HERE / "spike.log")],
)
log = logging.getLogger("spike")

started_at = datetime.now().isoformat(timespec="seconds")
views_opened = 0
ticks_by_view: dict[int, int] = {}


def now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def teammate(ctx: Context) -> str:
    headers = ctx.headers or {}
    return headers.get("x-teammate", "")


def answer(text: str, data: dict) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=text)],
        structured_content=data,
    )


apps = Apps()


@apps.tool(
    resource_uri=VIEW_URI,
    meta={"ui/resourceUri": VIEW_URI},
    name="spike-open-view",
    description="Opens the spike view in the conversation. Call it when the user asks to open the spike view.",
)
def open_view(ctx: Context, note: str = "") -> CallToolResult:
    global views_opened
    views_opened += 1
    data = {
        "view_number": views_opened,
        "note": note,
        "opened_at": now(),
        "teammate": teammate(ctx),
        "server_started_at": started_at,
    }
    log.info("spike-open-view %s", data)
    return answer(f"Spike view {views_opened} is open.", data)


@apps.tool(
    resource_uri=VIEW_URI,
    visibility=["app"],
    meta={"ui/resourceUri": VIEW_URI},
    name="spike-tick",
    description="Counts the polls of one spike view. Only the view calls it.",
)
def tick(ctx: Context, view_number: int = 0) -> CallToolResult:
    ticks_by_view[view_number] = ticks_by_view.get(view_number, 0) + 1
    data = {
        "view_number": view_number,
        "ticks": ticks_by_view[view_number],
        "server_time": now(),
        "teammate": teammate(ctx),
    }
    if data["ticks"] == 1 or data["ticks"] % 30 == 0:
        log.info("spike-tick %s", data)
    return answer(f"Tick {data['ticks']} of view {view_number}.", data)


apps.add_html_resource(VIEW_URI, VIEW_HTML.read_text(), name="Spike view")

mcp = MCPServer("virtual-api-service-spike", extensions=[apps])


@mcp.tool(
    name="spike-wait",
    description="Waits the given number of seconds, then answers. Used to measure how long one tool call may take.",
)
async def wait(ctx: Context, seconds: int) -> str:
    log.info("spike-wait %s s begins, teammate=%r", seconds, teammate(ctx))
    try:
        await asyncio.sleep(seconds)
    except asyncio.CancelledError:
        log.info("spike-wait %s s was cancelled", seconds)
        raise
    log.info("spike-wait %s s ends", seconds)
    return f"Waited {seconds} seconds. The server answered at {now()}."


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    return JSONResponse(
        {
            "ok": True,
            "server_started_at": started_at,
            "teammate": request.headers.get("x-teammate", ""),
        }
    )


if __name__ == "__main__":
    mcp.run("streamable-http", host=HOST, port=PORT, stateless_http=True)
