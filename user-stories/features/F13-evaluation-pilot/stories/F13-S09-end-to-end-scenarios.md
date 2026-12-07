---
id: F13-S09
feature: F13
title: Run end-to-end scenarios E2E-1 to E2E-8
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D9
due: 2026-12-23
blocked_by: [DEP-12, DEP-22]
depends_on_stories: [F04-S12, F13-S03, F13-S04, F13-S05, F12-S06, F14-S02]
params: [test_users, pilot_users, alarm_distribution_list]
human_gates: [A pilot user asks the E2E-1 and E2E-2 questions, Mitsui verifiers sign each scenario]
---

## Story

As Soma (solution architect), I want the eight end-to-end scenarios from feature list Section 4 run against the whole chain, so that Mitsui sees the load, assistant, clients, audit and teardown working together.

## Context

Feature list Section 4. Several scenarios reuse other stories' evidence: E2E-3 is F13-S05, E2E-4 and E2E-7 are F13-S04, E2E-5 uses F12-S06. E2E-6 (partial-load fault) must not run during the unattended window (Dec 14 to Dec 25) on the production load; run it before Dec 14 (F04-S12) and link the evidence. E2E-8 (teardown and redeploy) runs in a non-POC account or after Mitsui's keep, pause or tear-down decision, never against the live POC before the readout.

## Acceptance criteria

1. E2E-1: given a scheduled load, when a pilot user asks a question that depends on yesterday's change, then row counts match and the new value appears in Teams in under 60 seconds with the SQL.
   - verify: `scripts/e2e.sh --case e2e-1` exits 0.
   - gate: a pilot user asks the question.
2. E2E-2: given a cross-database question, when asked, then the answer matches the SME expected result and the SQL joins through the crosswalk.
   - verify: `scripts/e2e.sh --case e2e-2` exits 0.
3. E2E-3, E2E-4, E2E-5 and E2E-7: given the evidence from F13-S05, F13-S04 and F12-S06, when linked, then each scenario's pass condition is shown.
   - verify: `scripts/e2e.sh --case linked` exits 0 (all linked evidence paths exist and passed).
4. E2E-6: given the F04-S12 fault test, when linked, then the alarm reached `alarm_distribution_list` and half-loaded data was not served silently (or the gap is documented).
   - verify: `scripts/e2e.sh --case e2e-6` exits 0 against the F04-S12 evidence.
5. E2E-8: given the teardown script (F14-S02) and the repository, when run in a test account, then the environment returns to the same state per the runbook.
   - verify: `scripts/e2e.sh --case e2e-8 --account test` exits 0.
6. Given all eight results, when reviewed, then a Mitsui verifier signs each.
   - gate: Mitsui verifiers per the acceptance matrix.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-12 | A | Load window for E2E-1 | none |
| DEP-22 | A+D | A pilot user for E2E-1 and E2E-2 | Test user A |
| DEP-21 | A | SME expected answer for E2E-2 | none |

## Evidence

`user-stories/evidence/F13/e2e/` (one result per scenario).

## Status log

- 2026-12-05: created
