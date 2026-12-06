---
id: F13-S08
feature: F13
title: Publish the Week 6 test plan, rejection path and code freeze
tier: integrate
executor: mixed
owner: Mike
repo: planning
status: blocked
sow: D9
due: 2026-12-18
blocked_by: [DEP-23]
depends_on_stories: [F13-S01]
params: []
human_gates: [Noah Jackson confirms the UAT testers per day, CapNexus team confirms the code freeze]
---

## Story

As Mike (engagement manager), I want a Week 6 test plan that says who tests what each day, how a criterion is rejected in writing, and that code is frozen from Dec 18, so that Mitsui testing runs to a fixed plan.

## Context

Task list Week 5, Fri Dec 18; Week 6, Mon Dec 21 (walk-through). The plan follows `task-list/week-6/week-6-plan.md`. After Dec 18 a code change is only allowed to fix a failed test and needs a retest note.

## Acceptance criteria

1. Given the acceptance matrix, when the plan is written, then every matrix row is assigned to a test day and a Mitsui tester.
   - verify: `scripts/check-acceptance-matrix.sh --plan` exits 0 (no row without a day and tester).
   - gate: Noah Jackson confirms the testers (DEP-23).
2. Given the rejection path, when written, then it states how to reject a criterion in writing, the 8-business-day clock, and that silence is acceptance.
   - verify: `user-stories/evidence/F13/week-6-test-plan.md` contains a "Rejection path" section.
3. Given Dec 18, when the code freeze starts, then the freeze rule and the retest-note rule are recorded and each later merge links a failed test.
   - verify: `scripts/check-code-freeze.sh --since 2026-12-18` exits 0 for both code repositories.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-23 | C | UAT testers and verifiers | Roles only (InfoSec, Network, SMEs, IT, pilot lead) |

## Evidence

`user-stories/evidence/F13/week-6-test-plan.md`.

## Status log

- 2026-12-05: created
