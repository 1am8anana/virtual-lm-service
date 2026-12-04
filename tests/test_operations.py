from service_builder.refusal import NO_SUCH_SERVICE, STATUS_DOES_NOT_ALLOW, Refusal
from tests.conftest import A_SPEC, DRAFT, NOBODY, RELEASED, RETIRED


def test_flow_f_the_list_shows_every_service(operations):
    services = operations.list_services()["services"]
    statuses = {service["name"]: service["status"] for service in services}
    assert statuses == {
        "invoice-extract@finance.1.0": "released",
        "invoice-extract@finance.2.0": "drafted",
        "ticket-summary@helpdesk.1.0": "drafted",
        "ticket-triage@helpdesk.1.0": "retired",
        "ticket-triage@helpdesk.2.0": "released",
        "ticket-triage@helpdesk.3.0": "drafted",
    }


def test_the_spec_is_read_in_every_status(operations):
    for name in [DRAFT, RELEASED, RETIRED]:
        spec = operations.read_spec(name)
        assert set(spec) == {"name", "status", "description", "request_schema", "response_schema"}
        assert spec["name"] == name


def test_reading_a_spec_that_does_not_exist_is_refused(operations):
    refusal = operations.read_spec(NOBODY)
    assert isinstance(refusal, Refusal)
    assert refusal.check == NO_SUCH_SERVICE


def test_flow_e_a_released_service_is_retired(operations):
    assert operations.retire(RELEASED) == {"name": RELEASED, "status": "retired"}
    assert operations.read_spec(RELEASED)["status"] == "retired"


def test_flow_e_a_draft_is_deleted_and_its_name_is_free_again(operations, checks):
    assert operations.delete(DRAFT) == {"name": DRAFT, "deleted": True}
    assert operations.read_spec(DRAFT).check == NO_SUCH_SERVICE
    assert checks.check("write-spec", DRAFT, carried=A_SPEC) is None


def test_a_draft_is_released_and_is_then_read_only(operations):
    assert operations.release(DRAFT) == {"name": DRAFT, "status": "released"}
    assert operations.delete(DRAFT).check == STATUS_DOES_NOT_ALLOW
    assert operations.release(DRAFT).check == STATUS_DOES_NOT_ALLOW


def test_a_refused_action_changes_nothing(operations):
    assert operations.retire(DRAFT).check == STATUS_DOES_NOT_ALLOW
    assert operations.delete(RELEASED).check == STATUS_DOES_NOT_ALLOW
    assert operations.delete(RETIRED).check == STATUS_DOES_NOT_ALLOW
    assert operations.read_spec(DRAFT)["status"] == "drafted"
    assert operations.read_spec(RELEASED)["status"] == "released"
    assert operations.read_spec(RETIRED)["status"] == "retired"


def test_flow_a2_the_instruction_is_written_and_read_back(operations):
    written = operations.write_instruction(DRAFT, "Summarize the ticket in one sentence.")
    assert written == {
        "name": DRAFT,
        "instruction": "Summarize the ticket in one sentence.",
        "instruction_written_by": "user",
    }
    assert operations.read_instruction(DRAFT) == written


def test_a_service_with_no_instruction_reads_as_none(operations):
    assert operations.read_instruction(DRAFT) == {"name": DRAFT, "instruction": None, "instruction_written_by": None}


def test_a_new_instruction_takes_the_place_of_the_earlier_one(operations):
    operations.write_instruction(DRAFT, "First.")
    operations.write_instruction(DRAFT, "Second.")
    assert operations.read_instruction(DRAFT)["instruction"] == "Second."


def test_only_a_draft_takes_an_instruction(operations):
    assert operations.write_instruction(RELEASED, "Classify.").check == STATUS_DOES_NOT_ALLOW
    assert operations.write_instruction(RETIRED, "Classify.").check == STATUS_DOES_NOT_ALLOW
    assert operations.read_instruction(RELEASED)["instruction"] is None
