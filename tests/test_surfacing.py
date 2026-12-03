import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from commitment_capture import (  # noqa: E402
    Commitment,
    Event,
    Judgment,
    Ledger,
    Status,
    SurfacingEngine,
    Trigger,
    TriggerType,
    is_quiet_hours,
)

T0 = datetime(2026, 11, 26, 23, 52)


def make(
    cid: str,
    trigger: Trigger,
    person: str = "alex-r",
    waiting: bool = False,
    created: datetime = T0,
) -> Commitment:
    return Commitment(
        id=cid,
        person=person,
        what=f"task {cid}",
        source_ref="chat:example#nas",
        source_message_id=f"msg-{cid}",
        trigger=trigger,
        judgment=Judgment("commitment", "accepted", "quote", T0),
        counterpart_waiting=waiting,
        created_at=created,
    )


class SurfacingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.ledger = Ledger()
        self.engine = SurfacingEngine(self.ledger)

    def test_arrival_home_surfaces_open_record_once(self) -> None:
        self.ledger.register(make("1", Trigger(TriggerType.ARRIVAL_HOME)), owner_accepted=True)
        first = self.engine.on_event(Event(TriggerType.ARRIVAL_HOME, at=datetime(2026, 11, 27, 21, 54)))
        second = self.engine.on_event(Event(TriggerType.ARRIVAL_HOME, at=datetime(2026, 11, 28, 20, 0)))
        self.assertEqual([c.id for c in first], ["1"])
        self.assertEqual(second, [])
        self.assertIs(self.ledger.get("1").status, Status.SURFACED)

    def test_candidate_never_surfaces(self) -> None:
        self.ledger.register(make("1", Trigger(TriggerType.ARRIVAL_HOME)), owner_accepted=False)
        surfaced = self.engine.on_event(Event(TriggerType.ARRIVAL_HOME, at=datetime(2026, 11, 27, 21, 54)))
        self.assertEqual(surfaced, [])

    def test_quiet_hours_suppress(self) -> None:
        self.ledger.register(make("1", Trigger(TriggerType.ARRIVAL_HOME)), owner_accepted=True)
        surfaced = self.engine.on_event(Event(TriggerType.ARRIVAL_HOME, at=datetime(2026, 11, 28, 2, 30)))
        self.assertEqual(surfaced, [])
        self.assertIs(self.ledger.get("1").status, Status.OPEN)

    def test_next_contact_matches_person(self) -> None:
        self.ledger.register(make("1", Trigger(TriggerType.NEXT_CONTACT), person="alex-r"), owner_accepted=True)
        self.ledger.register(make("2", Trigger(TriggerType.NEXT_CONTACT), person="sam-k"), owner_accepted=True)
        surfaced = self.engine.on_event(
            Event(TriggerType.NEXT_CONTACT, at=datetime(2026, 11, 28, 12, 0), person="sam-k")
        )
        self.assertEqual([c.id for c in surfaced], ["2"])

    def test_time_trigger_fires_at_or_after_due(self) -> None:
        trigger = Trigger(TriggerType.TIME, detail="2026-11-28T09:00:00")
        self.ledger.register(make("1", trigger), owner_accepted=True)
        early = self.engine.on_event(Event(TriggerType.TIME, at=datetime(2026, 11, 28, 8, 0)))
        due = self.engine.on_event(Event(TriggerType.TIME, at=datetime(2026, 11, 28, 9, 0)))
        self.assertEqual(early, [])
        self.assertEqual([c.id for c in due], ["1"])

    def test_counterpart_waiting_surfaces_first(self) -> None:
        self.ledger.register(make("1", Trigger(TriggerType.ARRIVAL_HOME), waiting=False), owner_accepted=True)
        self.ledger.register(make("2", Trigger(TriggerType.ARRIVAL_HOME), waiting=True), owner_accepted=True)
        surfaced = self.engine.on_event(Event(TriggerType.ARRIVAL_HOME, at=datetime(2026, 11, 27, 21, 54)))
        self.assertEqual([c.id for c in surfaced], ["2", "1"])

    def test_quiet_hours_boundaries(self) -> None:
        self.assertTrue(is_quiet_hours(datetime(2026, 1, 1, 0, 0)))
        self.assertTrue(is_quiet_hours(datetime(2026, 1, 1, 6, 29)))
        self.assertFalse(is_quiet_hours(datetime(2026, 1, 1, 6, 30)))
        self.assertFalse(is_quiet_hours(datetime(2026, 1, 1, 23, 59)))


if __name__ == "__main__":
    unittest.main()
