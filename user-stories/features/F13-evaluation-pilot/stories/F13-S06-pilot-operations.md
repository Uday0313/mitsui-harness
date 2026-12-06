---
id: F13-S06
feature: F13
title: "Run the pilot: enablement, guide, defect log"
tier: integrate
executor: mixed
owner: Mike
repo: planning
status: blocked
sow: D9
due: 2026-12-14
blocked_by: [DEP-22]
depends_on_stories: [F10-S05]
params: [pilot_users]   # proposed: pilot_lead
human_gates: [Noah Jackson agrees in writing to open the pilot on Dec 14, Pilot users attend the enablement session]
---

## Story

As Mike (engagement manager), I want about 15 pilot users trained, given a one-page guide and asking questions with wrong answers logged, so that criterion 7 is met and the evaluation has real usage.

## Context

Task list Week 4, Thu Dec 10 (enablement and guide); Week 5, Mon Dec 14 (pilot opens), Wed Dec 16 (feedback review). The SOW and Kickoff Agenda put the pilot in Week 6; the task list opens it Dec 14 (RAID I-03), so written agreement is needed first. The guide can be drafted now.

## Acceptance criteria

1. Given the pilot start date, when proposed, then Noah Jackson agrees in writing to open the pilot on Dec 14.
   - gate: written agreement recorded in the RAID log (closes I-03).
2. Given the guide draft, when reviewed, then a one-page guide explains how to ask, what the table and SQL mean, the limits, and how to report a wrong answer.
   - verify: `user-stories/evidence/F13/pilot/one-page-guide.md` exists and has those four headings.
3. Given `pilot_users`, when the enablement session is held, then attendance is recorded and each user can open the pilot channel.
   - gate: pilot users attend the 30-minute session by Dec 10.
4. Given the pilot, when it ends, then each pilot user has asked at least five questions.
   - verify: `scripts/pilot-usage.sh` reads the F12 audit records and reports at least 5 questions per pilot user.
5. Given a reported wrong answer, when logged, then the defect log has the question, user, date, severity and fix status.
   - verify: `scripts/check-defect-log.sh` exits 0 (no row without severity).

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-22 | A+D | About 15 pilot users and a pilot lead | Test users A, B, C only |
| DEP-19 | C | Pilot channel approved | none |

## Evidence

`user-stories/evidence/F13/pilot/` (guide, attendance, usage report, defect log).

## Status log

- 2026-12-05: created
