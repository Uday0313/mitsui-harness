---
id: F13-S10
feature: F13
title: Write the evaluation report (Deliverable 9)
tier: integrate
executor: mixed
owner: Mike
repo: planning
status: blocked
sow: D9
due: 2026-12-24
blocked_by: [DEP-23]
depends_on_stories: [F13-S01, F13-S03, F13-S04, F13-S05, F13-S06, F13-S07, F13-S09, F04-S13]
params: []
human_gates: [Soma reviews the report, Noah Jackson receives Deliverable 9 with the acceptance form]
---

## Story

As Mike (engagement manager), I want an evaluation report that states the result of every acceptance criterion with its evidence, so that Deliverable 9 can be submitted and its review clock started.

## Context

Task list Week 6, Thu Dec 24. The report summarises the question-set score, security, permission and latency results, the unattended-load result (Dec 25 added after the holiday, RAID D-03), pilot usage and defects. The readout deck (F14-S05) reuses its figures.

## Acceptance criteria

1. Given the acceptance matrix, when the report is written, then it lists every item 9.4 criterion with pass, fail or rejected, and the evidence link.
   - verify: `scripts/check-acceptance-matrix.sh --report user-stories/evidence/F13/evaluation-report.md` exits 0 (every matrix row appears in the report).
2. Given the evaluation results, when reported, then the score is stated as correct out of 30 and the held-back questions are reported separately.
   - verify: the report's score matches the F13-S03 results file.
3. Given a failed or rejected criterion, when reported, then it has a cause and the written rejection reason or the fix.
   - gate: Soma reviews the report before it is sent.
4. Given the report, when submitted, then Noah Jackson receives it with an acceptance form and the 8-business-day review clock start date is recorded.
   - gate: Mike records the submission date in the RAID log.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-23 | C | Acceptance owner and verifier sign-offs | Rows marked "awaiting verifier" |

## Evidence

`user-stories/evidence/F13/evaluation-report.md` and the submission record.

## Status log

- 2026-12-05: created
