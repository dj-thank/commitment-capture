"""End-to-end demo with fictional data.

Story: in a chat, a friend asks the owner to finish setting up a home NAS
backup job. The owner replies "I'll do it tomorrow when I get home" — an
explicit acceptance, so the detection is registered OPEN with an
arrival-home trigger. That evening, the place-transition detector reports
the owner arriving home, and the promise surfaces — once. A second arrival
event surfaces nothing. The next day the owner says "done", and the record
closes.

Run:  python examples/demo.py
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from commitment_capture import (  # noqa: E402
    Commitment,
    Event,
    Judgment,
    Ledger,
    SurfacingEngine,
    Trigger,
    TriggerType,
)


def main() -> None:
    ledger = Ledger()
    engine = SurfacingEngine(ledger)

    judgment = Judgment(
        verdict="commitment",
        rationale="Owner accepted the task in their own words, with a "
                  "condition ('when I get home') that maps to arrival_home.",
        source_quote="I'll do it tomorrow when I get home — sorry!",
        judged_at=datetime(2026, 11, 26, 23, 52),
    )
    record = ledger.register(
        Commitment(
            id="c-0001",
            person="alex-r",  # fictional person key
            what="Finish setting up the home NAS backup job",
            source_ref="chat:example-server#nas",
            source_message_id="msg-1001",
            trigger=Trigger(TriggerType.ARRIVAL_HOME),
            judgment=judgment,
            counterpart_waiting=True,
            created_at=datetime(2026, 11, 26, 23, 52),
        ),
        owner_accepted=True,
    )
    print(f"registered: {record.id} status={record.status.value}")

    # A duplicate detection of the same message changes nothing.
    ledger.register(record, owner_accepted=True)
    print(f"after duplicate detection: {len(ledger)} record(s)")

    # Evening of the next day: the owner arrives home.
    surfaced = engine.on_event(
        Event(TriggerType.ARRIVAL_HOME, at=datetime(2026, 11, 27, 21, 54))
    )
    for item in surfaced:
        print(f"SURFACED: [{item.person}] {item.what}")

    # Leaving and coming home again does not re-surface it.
    again = engine.on_event(
        Event(TriggerType.ARRIVAL_HOME, at=datetime(2026, 11, 28, 20, 10))
    )
    print(f"second arrival surfaced: {len(again)}")

    # The owner reports completion in the same thread.
    ledger.close_done(record.id, reason="owner reported completion in-thread")
    print(f"closed: status={ledger.get(record.id).status.value}")


if __name__ == "__main__":
    main()
