"""Data model for the commitment-capture ledger.

A *commitment* is something the owner personally took on in a conversation
("I'll do it tomorrow when I get home", accepting a request, ...). Each record
is keyed by person, carries the judgment that classified it (so the owner can
overturn it later), and has exactly one surfacing trigger.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime


class TriggerType(enum.Enum):
    ARRIVAL_HOME = "arrival_home"
    ARRIVAL_OFFICE = "arrival_office"
    TIME = "time"
    NEXT_CONTACT = "next_contact"
    MANUAL = "manual"


class Status(enum.Enum):
    CANDIDATE = "candidate"    # counterpart asked; owner's acceptance unconfirmed
    OPEN = "open"              # confirmed, waiting for its trigger
    SURFACED = "surfaced"     # shown to the owner exactly once
    DONE = "done"              # completion detected / confirmed
    DROPPED = "dropped"        # lapsed or withdrawn; never resurfaces


@dataclass(frozen=True)
class Trigger:
    type: TriggerType
    # For TIME: an ISO-8601 datetime. For place/contact triggers: free detail
    # (e.g. a place label). Empty when the type alone is enough.
    detail: str = ""

    def to_dict(self) -> dict:
        return {"type": self.type.value, "detail": self.detail}

    @classmethod
    def from_dict(cls, data: dict) -> "Trigger":
        return cls(type=TriggerType(data["type"]), detail=data.get("detail", ""))


@dataclass
class Judgment:
    """The detection verdict, kept as evidence.

    Every registration stores why the text was judged a commitment (or only a
    candidate), with the source quote, so the owner can inspect and overturn
    any judgment. Overturns feed back into the judging material.
    """

    verdict: str  # "commitment" | "candidate" | "not_a_commitment"
    rationale: str
    source_quote: str
    judged_at: datetime

    def to_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "rationale": self.rationale,
            "source_quote": self.source_quote,
            "judged_at": self.judged_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Judgment":
        return cls(
            verdict=data["verdict"],
            rationale=data["rationale"],
            source_quote=data["source_quote"],
            judged_at=datetime.fromisoformat(data["judged_at"]),
        )


@dataclass
class Commitment:
    id: str
    person: str               # person key — the primary key of the ledger
    what: str                 # what was promised, in plain words
    source_ref: str           # thread reference (opaque to this module)
    source_message_id: str    # dedupe key: two agents may catch the same line
    trigger: Trigger
    judgment: Judgment
    status: Status = Status.CANDIDATE
    counterpart_waiting: bool = False  # someone is waiting on this -> priority
    created_at: datetime = field(default_factory=datetime.now)
    surfaced_at: datetime | None = None
    closed_reason: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "person": self.person,
            "what": self.what,
            "source_ref": self.source_ref,
            "source_message_id": self.source_message_id,
            "trigger": self.trigger.to_dict(),
            "judgment": self.judgment.to_dict(),
            "status": self.status.value,
            "counterpart_waiting": self.counterpart_waiting,
            "created_at": self.created_at.isoformat(),
            "surfaced_at": self.surfaced_at.isoformat() if self.surfaced_at else None,
            "closed_reason": self.closed_reason,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Commitment":
        surfaced = data.get("surfaced_at")
        return cls(
            id=data["id"],
            person=data["person"],
            what=data["what"],
            source_ref=data["source_ref"],
            source_message_id=data["source_message_id"],
            trigger=Trigger.from_dict(data["trigger"]),
            judgment=Judgment.from_dict(data["judgment"]),
            status=Status(data["status"]),
            counterpart_waiting=bool(data.get("counterpart_waiting", False)),
            created_at=datetime.fromisoformat(data["created_at"]),
            surfaced_at=datetime.fromisoformat(surfaced) if surfaced else None,
            closed_reason=data.get("closed_reason", ""),
        )
