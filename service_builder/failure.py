from dataclasses import dataclass


@dataclass(frozen=True)
class Failure:
    failure: str
    what: str
    why: str
    next_step: str

    def as_text(self) -> str:
        return f"{self.what} {self.why} {self.next_step}"

    def as_data(self) -> dict:
        return {
            "failed": True,
            "failure": self.failure,
            "what": self.what,
            "why": self.why,
            "next_step": self.next_step,
        }
