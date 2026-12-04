from service_builder.call_checks import CallChecks
from service_builder.refusal import Refusal
from service_builder.store import Store

SPEC_FIELDS = ("name", "status", "description", "request_schema", "response_schema")


class Operations:
    def __init__(self, store: Store, checks: CallChecks):
        self.store = store
        self.checks = checks

    def list_services(self) -> dict:
        return {"services": self.store.list_services()}

    def read_spec(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("read-spec", name)
        if refusal is not None:
            return refusal
        service = self.store.read_service(name)
        return {field: service[field] for field in SPEC_FIELDS}

    def release(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("release", name)
        if refusal is not None:
            return refusal
        self.store.set_status(name, "released")
        return {"name": name, "status": "released"}

    def retire(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("retire", name)
        if refusal is not None:
            return refusal
        self.store.set_status(name, "retired")
        return {"name": name, "status": "retired"}

    def delete(self, name: str) -> dict | Refusal:
        refusal = self.checks.check("delete", name)
        if refusal is not None:
            return refusal
        self.store.delete_service(name)
        return {"name": name, "deleted": True}
