"""Event-driven surfacing.

There is deliberately no clock polling here. The engine only reacts to
events produced elsewhere in the system:

* a place-transition detector reporting an arrival (home / office),
* a time trigger handed over from the calendar/reminder path,
* a new message arriving from a person (their open commitments become
  context for the reply decision, and may be surfaced with it).

When an event fires, matching OPEN commitments are returned once and moved
to SURFACED, so the same promise is never nagged twice. Quiet hours
(00:00-06:29 local) suppress surfacing entirely.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .ledger import Ledger
from .models import Commitment, TriggerType


def is_quiet_hours(at: datetime) -> bool:
    """00:00-06:29 local time is quiet: nothing surfaces."""
    return at.hour < 6 or (at.hour == 6 and at.minute <= 29)


@dataclass(frozen=True)
class Event:
    kind: TriggerType
    at: datetime
    person: str | None = None  # required for NEXT_CONTACT events


class SurfacingEngine:
    def __init__(self, ledger: Ledger) -> None:
        self._ledger = ledger

    def on_event(self, event: Event) -> list[Commitment]:
        """Return the commitments this event surfaces (each at most once)."""
        if is_quiet_hours(event.at):
            return []
        matches = [c for c in self._ledger.open_commitments() if self._matches(c, event)]
        # Someone waiting on the promise outranks a purely personal task.
        matches.sort(key=lambda c: (not c.counterpart_waiting, c.created_at))
        for record in matches:
            self._ledger.mark_surfaced(record.id, at=event.at)
        return matches

    @staticmethod
    def _matches(commitment: Commitment, event: Event) -> bool:
        trigger = commitment.trigger
        if trigger.type is not event.kind:
            return False
        if event.kind is TriggerType.NEXT_CONTACT:
            return event.person is not None and event.person == commitment.person
        if event.kind is TriggerType.TIME:
            try:
                due = datetime.fromisoformat(trigger.detail)
            except ValueError:
                return False
            return event.at >= due
        # Place arrivals (and MANUAL, if an event is ever emitted for it)
        # match on the trigger type alone.
        return True
