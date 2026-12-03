# Commitment Capture — Design

*Design document, 2026-11-27. Sanitized and translated for publication: no
real names, no private message contents, no infrastructure specifics.*

## Origin: one real case

- In a group chat about a home NAS, a friend posted a reminder about a
  maintenance task the owner had agreed to.
- The night before, the owner had written in the same thread: *"I'll do it
  tomorrow when I get home — sorry!"*
- The owner's agent surfaced the promise as a triage candidate; the owner
  said "remember this", and it was saved by hand into a memo.
- The owner's question — *"how do I make this kind of thing permanent?"* —
  led to the decision: **design it as a system**, not as another one-off memo.

This document designs the loop — catch → hold → surface on condition →
close — so it runs without manual steps.

## Purpose and non-goals

- **Purpose:** automatically catch the promises the owner makes in
  conversation (things they said they would do, or requests they accepted),
  remind them **once** when the condition (place, time, person) is met, and
  close the record when the promise is fulfilled.
- **Non-goals:** no automatic replies to counterparts, no nagging on the
  owner's behalf, no new notification channels. Fulfilling the promise is
  the owner's job; the system only manages remembering.

## Architecture: four stages

1. **Capture** — detect commitments in conversation streams and register them.
2. **Store** — hold them in a ledger, each with its surfacing condition.
3. **Surface** — present each record exactly once, the moment its condition fires.
4. **Close** — detect completion or lapse and remove the record from the open set.

## 1. Capture

- **Input:** the existing conversation stores (raw chat captures plus
  conversation digests). No new ingestion path is built.
- **Judgment, not keywords:** classification is done by an LLM given the
  whole thread, the person's file, and recent context. All judgment inputs
  and outputs are logged, in a form the owner can later overturn.
- **Detection tiers:**
  - **Confirmed** — the owner took on a future action in their own words
    ("I'll do it tomorrow", "when I get home"), or explicitly accepted
    someone's request.
  - **Candidate** — only the counterpart's request or reminder exists; the
    owner's acceptance is unconfirmed. Held as a candidate; the owner's next
    message in the thread confirms or kills it.
  - **Not captured** — jokes, social lubricant, wishes ("someday I'd like
    to…") are not promises. When in doubt, demote to candidate — never
    promote to confirmed.
- **Already-answered check:** the same rule used for reply triage (before
  surfacing anything, check the raw thread for the owner's later messages
  and reactions) applies to detection too. A promise the owner has already
  acted on is not registered, or is closed immediately.
- **Registration is person-keyed:** every record carries *who the promise
  was made to*.

## 2. Store

- The canonical store is a dedicated commitments ledger. Documents and
  memos on the agent side are derivatives.
- **Record shape:**
  - `id` / `person` (person key) / `what` / `source` (thread reference +
    timestamp and id of the source message)
  - `trigger`: `{type: arrival_home | arrival_office | time | next_contact | manual, detail}`
  - `status`: `candidate | open | surfaced | done | dropped`
  - `evidence`: reference to the judgment log (why it was judged a promise,
    with the source quote)
- **Relation to the general task tracker:** only long-term, significant
  commitments are promoted to tracked items. Everyday small promises live
  and die inside the ledger, so the tracker is not flooded.
- **Deduplication:** keyed by the source message id. Two agents detecting
  the same line produce one record.

## 3. Surface

- **Event-driven only.** The system never polls the clock to watch the
  owner's context:
  - **Place triggers** — when a place-transition detector reports an
    arrival (home, office), the open commitments bound to that place are
    evaluated with it. (The NAS case was `arrival_home`.)
  - **Time triggers** — promises with an owner-specified time are handed to
    the existing calendar/reminder path. No new notification machinery.
  - **Person triggers** — when a new message arrives from a person, their
    open commitments ride along as context for the reply decision.
- **Presentation:** once, briefly. After surfacing, a record is not shown
  again unless its condition materially changes or the owner brings it up.
  Notifications follow the owner's standing rule: few, bundled, and
  update-in-place rather than repeated new posts.
- **Quiet hours** (00:00–06:29): nothing surfaces.

## 4. Close

- The owner's follow-up statements ("done", "finished") or traces of the
  work progressing in the same thread make a record a *done* candidate.
  Clear evidence closes automatically; ambiguous cases go to the owner for
  a one-tap confirmation.
- Lapsed promises (the conversation moved on, the deadline passed) become
  `dropped`, with the reason recorded. Dropped records never resurface.

## False positives and safety valves

- At the start, the *confirmed* tier is deliberately narrow: only the
  owner's explicit acceptance auto-registers. Counterpart-only pressure
  stays a candidate.
- Every registration carries evidence (the source quote). The owner can
  overturn any record at any time ("that wasn't a promise"); overturns feed
  back into the judging material, closing the loop: log → evaluate →
  improve the material → re-verify.
- Anti-noise: only a few new reminders surface per day. Priority order:
  promises someone is waiting on > purely personal tasks.

## Integration points

| Component | Role in this system |
|---|---|
| Conversation store | Detection input. No new ingestion. |
| Reply-triage pipeline | Minimal implementation path: add "commitment candidate" as an output alongside "needs reply". |
| Place-transition detector (snapshots every few minutes) | Detects arrivals; on transition, looks up the ledger. |
| People directory | Canonical source of person keys. |
| Calendar / reminders | Sink for time-triggered commitments. |
| Second agent instance | Detection may be performed by either agent instance; both write to the same ledger, deduplicated by message id. |

## Implementation phases

- **Phase 0 (manual, first night):** treat the NAS case as ledger record #1
  and surface it once on arrival home. Validates the record shape and the
  firing pattern with a real example. (Registration itself is still manual.)
- **Phase 1 (semi-automated detection):** triage proposes commitment
  candidates; the agent verifies the grounds (source quote, owner's
  acceptance) and registers them.
- **Phase 2 (automated detection):** detections meeting the confirmed tier
  register automatically, with a brief notice to the owner. Owner overturns
  train the judgment.
- **Phase 3 (closing + person triggers):** automated completion detection,
  and open commitments attached as context when a person writes in.

## Open questions (owner decisions)

- Candidate surfacing frequency: show each candidate as it appears, or
  bundle them into the morning summary?
- May time-specified commitments be added to the calendar automatically?
  (Calendar auto-add is already permitted for plans decided in
  conversation, but commitments are a different animal and need their own
  decision.)

## Example record (the Phase 0 case, sanitized)

- **person:** a friend (person key in the people directory)
- **what:** a home NAS maintenance task discussed in a group chat; the
  owner took it on with "I'll do it tomorrow when I get home"
- **source:** the group chat thread; owner's acceptance message, and the
  counterpart's reminder the next morning
- **trigger:** `arrival_home` (the following evening)
- **status:** `open` — confirmed by the owner's "remember this"
