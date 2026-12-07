---
id: F14-S05
feature: F14
title: Prepare and hold the readout (Deliverable 10)
tier: integrate
executor: mixed
owner: Mike
repo: planning
status: blocked
sow: D10
due: 2026-12-24
blocked_by: [DEP-28]
depends_on_stories: [F13-S10, F14-S04]
params: []   # proposed: readout_attendees, post_poc_decision
human_gates: [Soma reviews the deck, Noah Jackson records the keep, pause or tear-down decision]
---

## Story

As Mike (engagement manager), I want a readout deck with results per criterion, the actual-usage run cost and a next-phase recommendation, so that Noah Jackson can decide to keep, pause or tear down the POC.

## Context

Task list Week 5, Thu Dec 17 (draft); Week 6, Thu Dec 24 (readout). Figures come from the evaluation report (F13-S10) and the run-cost report (F14-S04). Next-phase options from the feature list: Quorum, QLS/LIS, Oracle, geospatial, and wider database scope (scope call 2026-11-23).

## Acceptance criteria

1. Given the deck, when checked, then it has one slide or table row per acceptance criterion with its result, the run-cost estimate, and a next-phase recommendation.
   - verify: `scripts/check-readout.sh` exits 0 against the deck outline. Script created by this story.
   - gate: Soma reviews the deck.
2. Given the readout date, when scheduled, then the attendees named by Noah Jackson are invited for Dec 24.
   - gate: Noah Jackson names the attendees (DEP-28).
3. Given the readout, when held, then Noah Jackson's keep, pause or tear-down decision is recorded with the date.
   - gate: Noah Jackson records the decision; Mike logs it in the RAID log.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-28 | A+C | Readout attendees and the post-POC decision | Draft deck without attendees |

## Evidence

Deck and decision record in `user-stories/evidence/F14/readout/`.

## Status log

- 2026-12-05: created
