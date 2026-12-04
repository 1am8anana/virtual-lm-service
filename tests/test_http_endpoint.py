import httpx2
import pytest

from service_builder import worker_client
from service_builder.server import build_server
from service_builder.settings import Settings
from service_builder.worker_client import WorkerReply
from tests.conftest import DRAFT, NOBODY, RELEASED, RETIRED, SUMMARY, TICKET
from tests.stand_ins import answered

pytestmark = pytest.mark.anyio


@pytest.fixture
def http(store, worker, claude) -> httpx2.AsyncClient:
    app = build_server(Settings(), store, worker, claude).streamable_http_app(stateless_http=True)
    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url="http://127.0.0.1")


@pytest.fixture
def summary_service(store) -> str:
    store.write_instruction(DRAFT, "Summarize the ticket in one sentence.", "user")
    return DRAFT


async def test_flow_l_200_the_name_the_status_and_the_response(http, worker, summary_service):
    worker.will_reply(answered(SUMMARY))
    reply = await http.post(f"/services/{summary_service}", json=TICKET)
    assert reply.status_code == 200
    assert reply.json() == {"service": summary_service, "status": "drafted", "response": SUMMARY}


async def test_400_the_body_is_not_json(http, summary_service):
    reply = await http.post(f"/services/{summary_service}", content="subject=Charged twice")
    assert reply.status_code == 400
    assert reply.json()["what"] == "The body of the request is not JSON."


async def test_400_the_body_does_not_fit_the_request_schema(http, summary_service):
    reply = await http.post(f"/services/{summary_service}", json={"subject": "No body"})
    assert reply.status_code == 400
    assert reply.json()["why"] == "`body` is missing."


async def test_404_no_service_has_this_name(http):
    reply = await http.post(f"/services/{NOBODY}", json=TICKET)
    assert reply.status_code == 404


async def test_409_the_service_is_retired(http):
    reply = await http.post(f"/services/{RETIRED}", json=TICKET)
    assert reply.status_code == 409


async def test_409_the_service_has_no_instruction(http):
    reply = await http.post(f"/services/{RELEASED}", json=TICKET)
    assert reply.status_code == 409


async def test_502_the_worker_gave_no_usable_answer(http, worker, summary_service):
    worker.will_reply(WorkerReply(worker_client.TOO_LATE))
    reply = await http.post(f"/services/{summary_service}", json=TICKET)
    assert reply.status_code == 502
    assert reply.json()["failure"] == "no_usable_answer"


async def test_503_the_worker_could_not_be_reached(http, worker, summary_service):
    worker.will_reply(WorkerReply(worker_client.NOT_REACHED, detail="There is no connection to the worker."))
    reply = await http.post(f"/services/{summary_service}", json=TICKET)
    assert reply.status_code == 503
    assert reply.json()["failure"] == "worker_not_reached"


async def test_every_answer_but_200_carries_the_reason_and_the_next_step(http, worker, summary_service):
    worker.will_reply(WorkerReply(worker_client.TOO_LATE))
    replies = [
        await http.post(f"/services/{summary_service}", content="not json"),
        await http.post(f"/services/{NOBODY}", json=TICKET),
        await http.post(f"/services/{RETIRED}", json=TICKET),
        await http.post(f"/services/{summary_service}", json=TICKET),
    ]
    for reply in replies:
        body = reply.json()
        assert body["what"] and body["why"] and body["next_step"]
