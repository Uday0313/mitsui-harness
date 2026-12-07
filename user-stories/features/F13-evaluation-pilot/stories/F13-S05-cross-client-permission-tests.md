---
id: F13-S05
feature: F13
title: Run the User A, B and C tests across Teams, Claude Code and Claude Desktop
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D9
due: 2026-12-15
blocked_by: [DEP-14]
depends_on_stories: [F07-S05, F07-S06, F10-S05, F11-S04]
params: [test_users, masked_column, access_matrix_file, identity_mode]
human_gates: [Each test user signs in for the run, Mitsui InfoSec verifies the results on Dec 22]
---

## Story

As Soma (solution architect), I want the same User A, B and C permission test run through Teams, Claude Code and Claude Desktop, so that the results match the signed access matrix in every client.

## Context

Task list Week 5, Tue Dec 15; Week 6, Tue Dec 22 (re-run after any fix). Covers E2E-3. Reuses the F07-S05 permission test harness with a client adapter per channel. This story also closes F07 criterion 5 (identical results through the Gateway, Teams, Claude Code and Claude Desktop). Default `identity_mode` is `group_fallback` (decided 2026-12-05).

## Acceptance criteria

1. Given User A, when the test questions run in each client, then all approved tables and the unmasked `masked_column` are returned.
   - verify: `make test-permissions ENV=poc CLIENT=teams|claude-code|claude-desktop USER=A` exits 0 for each client.
2. Given User B, when the same questions run, then approved tables are returned and `masked_column` is masked.
   - verify: same target with `USER=B` exits 0 for each client.
3. Given User C, when the same questions run, then no restricted table and no masked column is returned.
   - verify: same target with `USER=C` exits 0 for each client.
4. Given the nine runs, when compared, then each client's result equals the expected row of `access_matrix_file`.
   - verify: `scripts/compare-permission-results.sh` exits 0.
   - gate: each test user signs in interactively; tokens are never stored.
5. Given the results, when reviewed, then Mitsui InfoSec signs criterion 3.
   - gate: Mitsui InfoSec verifies on Dec 22.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | D+B+A | Test users A, B and C | none |
| DEP-16 | A+C | Signed masked column | Demonstration column pending approval |
| DEP-20 | C+E | Claude Desktop on the Mitsui Claude Team plan | Claude Code only |

## Evidence

`user-stories/evidence/F13/permissions/` (one result file per client and user).

## Status log

- 2026-12-05: created
