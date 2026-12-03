# Commitment Capture

**Catch the promises you make in chat — and be reminded exactly once, when it matters.**

People make small promises in chat all the time: *"I'll do it tomorrow when I get home."* Then life happens, and the promise quietly evaporates — until the other person has to nag. Commitment Capture is a pipeline that watches the owner's own conversation streams, detects the commitments the owner personally takes on, stores them in a ledger keyed by person with a surfacing condition attached, and presents each one **exactly once**, at the moment its condition fires — arriving home, reaching the office, a set time, or the next message from that person. When completion evidence appears, the record closes itself.

## How it works

```
capture ──▶ judge ──▶ store ──▶ surface ──▶ close
```

1. **Capture** — New messages from the owner's existing conversation stores (chat streams and digests) are screened for commitments. No new ingestion pipeline; the detector reads what already flows in.
2. **Judge** — An LLM judges each candidate with the full thread, the person's file, and recent context — never keyword matching. The verdict, its rationale, and the source quote are logged with the record, so every judgment can be inspected and overturned by the owner. Overturns feed back into the judging material (a closed improvement loop: log → evaluate → improve the material → re-verify).
3. **Store** — Confirmed commitments enter a ledger whose primary key is the **person**: who the promise was made to, what it is, where it came from, and what should trigger the reminder. Detections without the owner's own acceptance stay *candidates* and are never treated as promises. Registrations are deduplicated by source message id, so two agents watching the same stream produce one record.
4. **Surface** — Surfacing is purely **event-driven** — there is no clock polling of the owner's context. A place-transition detector (arrived home / arrived at office), the calendar path (time-specified promises), or a new message from the person fires the matching records. Each record surfaces once, briefly; promises someone is waiting on outrank purely personal tasks. Quiet hours (00:00–06:29) suppress everything.
5. **Close** — A follow-up from the owner ("done", "finished") or visible progress in the same thread closes the record, with the reason kept. Lapsed promises are dropped with a reason and never resurface.

## Design principles

- **LLM judgment over mechanical thresholds.** Whether a line of chat is a promise depends on context — who said it, what came before, whether the owner accepted or was merely asked. Keyword rules cannot tell a joke, a wish ("someday I want to…"), and a commitment apart; a judge with the full thread can, and ambiguous cases fall to *candidate*, never to *confirmed*.
- **Evidence first, judgments overturnable.** Every record carries its source quote and the judge's rationale. The owner can overturn any judgment at any time; nothing is a black box.
- **Person is the primary key.** Commitments are obligations to people, so the ledger is shaped person-first: "what do I owe this person, and when should it come back to me?"
- **Event-driven, surface once.** Reminders that repeat become noise and get ignored. One surfacing, at the moment the condition is actually true, beats ten scheduled pings.
- **No new notification surface.** The system never messages the counterpart, never nags on the owner's behalf, and adds no new channels — it only decides *what the owner should be shown, when*.

## This repository

This repo is a clean-room reference implementation of the core of the system — the ledger and the surfacing-condition logic — plus the full design document. The production system runs on the author's private personal-agent infrastructure (conversation stores, place-transition detection, people directory); those parts contain private data and are not published. All data in this repo is fictional.

```
docs/design.md                  the full design (sanitized, English)
src/commitment_capture/         models, ledger, surfacing engine (stdlib only)
examples/demo.py                end-to-end walkthrough with fictional data
tests/                          unittest suite for the ledger + surfacing rules
```

Run the demo and tests (Python 3.11+, no dependencies):

```sh
python examples/demo.py
python -m unittest discover -s tests
```

## The first real case

The system was designed around a real incident. In a group chat, a friend reminded the owner about a home NAS maintenance task; the owner replied *"I'll do it tomorrow when I get home — sorry!"* The promise was caught by hand that time, and it surfaced once when the owner arrived home the next evening. The owner's follow-up question — *"how do I make this permanent, as a system?"* — produced the design in `docs/design.md`, with that NAS promise as record #1 (Phase 0).

## Status

Design complete; the ledger/surfacing core in this repo is implemented and tested. In the production setup, detection is being automated in phases (manual registration → triage-proposed candidates with human confirmation → automatic registration for explicit acceptances), and completion detection is connected last. Open design questions are listed at the end of `docs/design.md`.

## License

MIT — see [LICENSE](LICENSE).
