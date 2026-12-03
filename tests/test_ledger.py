import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from commitment_capture import (  # noqa: E402
    Commitment,
    Judgment,
    Ledger,
    Status,
    Trigger,
    TriggerType,
)

T0 = datetime(2026, 11, 26, 23, 52)


def make(message_id: str = "msg-1", person: str = "alex-r") -> Commitment:
    return Commitment(
        id=f"c-{message_id}",
        person=person,
        what="Finish setting up the home NAS backup job",
        source_ref="chat:example#nas",
        source_message_id=message_id,
        trigger=Trigger(TriggerType.ARRIVAL_HOME),
        judgment=Judgment(
            verdict="commitment",
            rationale="Owner accepted in their own words.",
            source_quote="I'll do it tomorrow when I get home",
            judged_at=T0,
        ),
        created_at=T0,
    )


class LedgerTest(unittest.TestCase):
    def test_accepted_detection_opens(self) -> None:
        ledger = Ledger()
        record = ledger.register(make(), owner_accepted=True)
        self.assertIs(record.status, Status.OPEN)

    def test_unaccepted_detection_stays_candidate(self) -> None:
        ledger = Ledger()
        record = ledger.register(make(), owner_accepted=False)
        self.assertIs(record.status, Status.CANDIDATE)
        self.assertEqual(ledger.open_commitments(), [])

    def test_duplicate_source_message_is_deduped(self) -> None:
        ledger = Ledger()
        first = ledger.register(make(), owner_accepted=True)
        second = ledger.register(make(), owner_accepted=True)
        self.assertIs(first, second)
        self.assertEqual(len(ledger), 1)

    def test_confirm_promotes_candidate(self) -> None:
        ledger = Ledger()
        record = ledger.register(make(), owner_accepted=False)
        ledger.confirm(record.id)
        self.assertIs(ledger.get(record.id).status, Status.OPEN)

    def test_person_is_the_primary_key(self) -> None:
        ledger = Ledger()
        ledger.register(make("msg-1"), owner_accepted=True)
        ledger.register(make("msg-2", person="sam-k"), owner_accepted=True)
        self.assertEqual([c.id for c in ledger.for_person("alex-r")], ["c-msg-1"])

    def test_jsonl_round_trip(self) -> None:
        ledger = Ledger()
        ledger.register(make(), owner_accepted=True)
        restored = Ledger.loads(ledger.dumps())
        record = restored.get("c-msg-1")
        self.assertIs(record.status, Status.OPEN)
        self.assertEqual(record.trigger.type, TriggerType.ARRIVAL_HOME)
        self.assertEqual(record.judgment.verdict, "commitment")


if __name__ == "__main__":
    unittest.main()
