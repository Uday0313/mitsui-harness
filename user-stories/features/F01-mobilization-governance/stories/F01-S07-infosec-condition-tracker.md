---
id: F01-S07
feature: F1
title: Track each InfoSec condition to its gate and confirm it by email
tier: build
executor: mixed
owner: Soma
repo: planning
status: ready
sow: D1
due: 2026-12-08
blocked_by: []
depends_on_stories: [F01-S01]
params: []
human_gates: [Soma sends each confirmation email to Matt Schiefelbein, copying Noah Jackson and Sean, before the gate opens]
---

## Story

As Soma (solution architect), I want one tracker that maps every InfoSec condition from the 2026-12-03 approval to the story gate it affects and to the email that confirms it is met, so that no gate opens without the confirmation InfoSec Q2 requires.

## Context

InfoSec approved Q1 to Q12 on 2026-12-03 (`user-stories/evidence/infosec/approval-2026-12-03.md`, RAID D-17). Q2 says CapNexus confirms by email how each condition is met before the gate it affects, and that a design change needs a new email approval (about 5 business days, Q1; RAID R-06). The Week 3 task list (Fri Dec 4) had the first confirmation email to Matt Schiefelbein; no story owned it.

Out of scope: changing any condition. A change goes to Matt Schiefelbein as a new approval request.

## Acceptance criteria

1. Given the approval record, when the tracker is written, then `user-stories/evidence/infosec/condition-tracker.md` has one row per condition in Q3 to Q12, each with: condition text, gate story and criterion, evidence that shows it is met, confirmation email date, status.
   - verify: `python scripts/check_infosec_tracker.py` exits 0 (every Q3 to Q12 condition present; every gate story ID exists under `features/`). Script created by this story.
2. Given a gate story (F03-S05, F04-S09, F09-S06, F10-S04, F11-S04, F12-S02, F14-S02), when its status changes to in-progress, then its tracker rows show a confirmation email date or the story records why none is needed.
   - verify: `python scripts/check_infosec_tracker.py --gates` exits 0.
3. Given a planned change to the approved design (new tables, Region, model provider, internet-facing endpoint, raised limit), when it is identified, then it is logged as a tracker row with status `approval-needed` and sent to Matt Schiefelbein as one batched request.
   - gate: Soma sends the request; Matt Schiefelbein approves by email.
4. Given the Week 3 confirmations due before the first gates (Q3 VPN firewall limited to the DMS subnet and TCP 1433 with tunnel logs kept; Q4 IKE/IPsec values pinned; Q5 read-only login as in D1), when sent, then the email date is recorded in the tracker.
   - gate: Soma sends the email to Matt Schiefelbein, copying Noah Jackson and Sean.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-05 | C | InfoSec approval (resolved 2026-12-03) | none |
| DEP-24 | A | Entra group for log readers (Q9) | Row stays open |

## Evidence

`user-stories/evidence/infosec/condition-tracker.md` and the confirmation emails saved under `user-stories/evidence/infosec/`.

## Status log

- 2026-12-05: created. Covers the Week 3 Fri Dec 4 task "email Matt Schiefelbein how each InfoSec condition is met".
