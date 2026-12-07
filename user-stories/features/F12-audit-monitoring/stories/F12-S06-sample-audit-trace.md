---
id: F12-S06
feature: F12
title: Trace 20 sampled pilot questions end to end
tier: integrate
executor: mixed
owner: Soma
repo: planning
status: blocked
sow: D8
due: 2026-12-22
blocked_by: [DEP-22, DEP-24]
depends_on_stories: [F12-S01, F12-S02, F12-S04, F10-S05]
params: [pilot_users, identity_mode]
human_gates: [Mitsui IT and InfoSec verify the 20 sampled records]
---

## Story

As a Mitsui InfoSec reviewer, I want 20 pilot questions picked at random and traced to a named user, SQL, time and row count, so that I can accept the audit criterion with evidence.

## Context

Task list Week 6, Tue Dec 22: Mitsui IT and InfoSec verify audit log samples. Needs real pilot usage (DEP-22) and the named log readers (DEP-24). Uses the saved query from F12-S01.

## Acceptance criteria

1. Given pilot usage, when the sampler runs, then it picks 20 questions at random across at least 5 pilot users and writes one trace per question.
   - verify: `scripts/sample-audit.sh --env poc --count 20` exits 0. Script created by this story in the Code repository or reused from F12-S01.
2. Given the 20 traces, when checked, then each shows a named user, question, tool calls, SQL, timestamp and row count, with no missing field.
   - verify: the sampler marks PASS for all 20.
3. Given `identity_mode: group_fallback`, when the traces are reviewed, then each still names a person, not a group role.
   - verify: the sampler checks the user field is a person's UPN.
4. Given the traces, when reviewed by Mitsui, then IT and InfoSec sign off criterion 1 and 2 of F12.
   - gate: Mitsui IT and InfoSec sign.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-22 | A+D | Active pilot users | none |
| DEP-24 | A | Named log readers | none |

## Evidence

Traces and sign-off in `user-stories/evidence/F12/audit-sample/`.

## Status log

- 2026-12-05: created
