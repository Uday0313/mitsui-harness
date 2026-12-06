---
id: F13-S07
feature: F13
title: Produce the latency report and get the pilot lead's confirmation
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D9
due: 2026-12-16
blocked_by: [DEP-22]
depends_on_stories: [F12-S03, F10-S04]
params: [timeout_question_s]   # proposed: pilot_lead
human_gates: [Mitsui pilot lead confirms typical answers arrive within 60 seconds]
---

## Story

As the CapNexus integration and test engineer, I want a latency report for Teams answers from the dashboard, so that the pilot lead can confirm typical answers arrive within 60 seconds.

## Context

Task list Week 5, Wed Dec 16 (measure); Week 6, Wed Dec 23 (pilot lead confirms). Uses the F12-S03 dashboard. The report shows median and p90 for the frozen question set and for pilot traffic.

## Acceptance criteria

1. Given the frozen question set run through Teams, when measured, then median and p90 end-to-end latency are recorded and both are under 60 seconds.
   - verify: `scripts/latency-report.sh --env poc --source eval` exits 0 and writes the report.
2. Given pilot traffic since Dec 14, when measured, then the same report shows median and p90 for real questions.
   - verify: `scripts/latency-report.sh --env poc --source pilot` exits 0.
3. Given the report, when reviewed, then the pilot lead confirms the 60-second claim in writing.
   - gate: Mitsui pilot lead confirms on Dec 23.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-22 | A+D | Pilot users and a named pilot lead | Evaluation run only |

## Evidence

`user-stories/evidence/F13/latency/` (report and dashboard export).

## Status log

- 2026-12-05: created
