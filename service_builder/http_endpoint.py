import json
import logging

from mcp.server.mcpserver import MCPServer
from starlette.requests import Request
from starlette.responses import JSONResponse

from service_builder import refusal, run_a_service
from service_builder.call_checks import body_is_not_json
from service_builder.failure import Failure
from service_builder.operations import Operations
from service_builder.refusal import Refusal

log = logging.getLogger("service_builder.http_endpoint")

STATUS_CODE_OF_A_REFUSAL = {
    refusal.NO_SUCH_SERVICE: 404,
    refusal.STATUS_DOES_NOT_ALLOW: 409,
    refusal.SERVICE_LACKS_SOMETHING: 409,
    refusal.CALL_CARRIES_SOMETHING_UNACCEPTABLE: 400,
}

STATUS_CODE_OF_A_FAILURE = {
    run_a_service.NO_USABLE_ANSWER: 502,
    run_a_service.WORKER_NOT_REACHED: 503,
}


def answer(outcome: dict | Refusal | Failure) -> JSONResponse:
    if isinstance(outcome, Refusal):
        return JSONResponse(outcome.as_data(), status_code=STATUS_CODE_OF_A_REFUSAL[outcome.check])
    if isinstance(outcome, Failure):
        return JSONResponse(outcome.as_data(), status_code=STATUS_CODE_OF_A_FAILURE[outcome.failure])
    return JSONResponse(outcome, status_code=200)


def register_http_endpoint(mcp: MCPServer, operations: Operations) -> None:
    @mcp.custom_route("/services/{name}", methods=["POST"])
    async def use_a_service(request: Request) -> JSONResponse:
        name = request.path_params["name"]
        try:
            body = json.loads(await request.body())
        except ValueError:
            reply = answer(body_is_not_json())
        else:
            reply = answer(await operations.call_service(name, body))
        log.info("POST /services/%s answered %s", name, reply.status_code)
        return reply
