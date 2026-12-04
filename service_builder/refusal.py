from dataclasses import dataclass

NO_SUCH_SERVICE = "no_such_service"
NAME_DOES_NOT_FIT = "name_does_not_fit"
STATUS_DOES_NOT_ALLOW = "status_does_not_allow"
RUN_IS_GOING = "run_is_going"
SERVICE_LACKS_SOMETHING = "service_lacks_something"
CALL_CARRIES_SOMETHING_UNACCEPTABLE = "call_carries_something_unacceptable"


@dataclass(frozen=True)
class Refusal:
    check: str
    what: str
    why: str
    next_step: str

    def as_text(self) -> str:
        return f"{self.what} {self.why} {self.next_step}"

    def as_data(self) -> dict:
        return {
            "refused": True,
            "check": self.check,
            "what": self.what,
            "why": self.why,
            "next_step": self.next_step,
        }
