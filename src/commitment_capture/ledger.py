"""The person-keyed commitment ledger.

Invariants enforced here:

* Registration is deduplicated by source message id — the same line caught
  twice (e.g. by two agents watching the same stream) becomes one record.
* A detection becomes OPEN only when the owner personally accepted the task
  in their own words. A counterpart's request or nagging alone stays a
  CANDIDATE and is never surfaced as a confirmed promise.
* SURFACED is terminal for surfacing: a record is shown once, then never
  again unless its condition materially changes (handled by re-registering
  a new record, not by re-surfacing this one).
"""

from __future__ import annotations

import json
from datetime import datetime

from .models import Commitment, Status


class Ledger:
    def __init__(self) -> None:
        self._by_id: dict[str, Commitment] = {}
        self._by_source_message: dict[str, str] = {}  # source_message_id -> id

    # -- registration -----------------------------------------------------

    def register(self, commitment: Commitment, *, owner_accepted: bool) -> Commitment:
        """Add a detected commitment, or return the existing record.

        ``owner_accepted`` is the judgment outcome: True only when the owner
        took the task on in their own words (or explicitly accepted a
        request). Anything else is held as a CANDIDATE.
        """
        existing_id = self._by_source_message.get(commitment.source_message_id)
        if existing_id is not None:
            return self._by_id[existing_id]
        commitment.status = Status.OPEN if owner_accepted else Status.CANDIDATE
        self._by_id[commitment.id] = commitment
        self._by_source_message[commitment.source_message_id] = commitment.id
        return commitment

    def confirm(self, commitment_id: str) -> Commitment:
        """Promote a CANDIDATE to OPEN (owner confirmed it is a promise)."""
        record = self._by_id[commitment_id]
        if record.status is Status.CANDIDATE:
            record.status = Status.OPEN
        return record

    # -- lifecycle ----------------------------------------------------------

    def mark_surfaced(self, commitment_id: str, *, at: datetime) -> Commitment:
        record = self._by_id[commitment_id]
        if record.status is not Status.OPEN:
            raise ValueError(f"only OPEN commitments can surface (id={commitment_id})")
        record.status = Status.SURFACED
        record.surfaced_at = at
        return record

    def close_done(self, commitment_id: str, *, reason: str = "") -> Commitment:
        record = self._by_id[commitment_id]
        record.status = Status.DONE
        record.closed_reason = reason
        return record

    def drop(self, commitment_id: str, *, reason: str) -> Commitment:
        record = self._by_id[commitment_id]
        record.status = Status.DROPPED
        record.closed_reason = reason
        return record

    # -- queries ------------------------------------------------------------

    def get(self, commitment_id: str) -> Commitment:
        return self._by_id[commitment_id]

    def for_person(self, person: str) -> list[Commitment]:
        """All records for one person — person is the ledger's primary key."""
        return sorted(
            (c for c in self._by_id.values() if c.person == person),
            key=lambda c: c.created_at,
        )

    def open_commitments(self) -> list[Commitment]:
        return [c for c in self._by_id.values() if c.status is Status.OPEN]

    def __len__(self) -> int:
        return len(self._by_id)

    # -- persistence (JSONL, one record per line) ---------------------------

    def dumps(self) -> str:
        return "".join(
            json.dumps(c.to_dict(), ensure_ascii=False) + "\n"
            for c in sorted(self._by_id.values(), key=lambda c: c.created_at)
        )

    @classmethod
    def loads(cls, text: str) -> "Ledger":
        ledger = cls()
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            record = Commitment.from_dict(json.loads(line))
            ledger._by_id[record.id] = record
            ledger._by_source_message[record.source_message_id] = record.id
        return ledger
