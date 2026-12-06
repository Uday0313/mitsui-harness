---
id: F10-S05
feature: F10
title: Enrol the pilot users and check User A, B and C results in Teams
tier: integrate
executor: mixed
owner: Mike
repo: project-mep-AWS-Code
status: blocked
sow: D6
due: 2026-12-10
blocked_by: [DEP-22, DEP-14]
depends_on_stories: [F10-S04, F07-S05, F07-S06]
params: [pilot_users, test_users, entra_groups, access_matrix_file]
human_gates: [Noah Jackson names the pilot users, Matt Schiefelbein adds them to the Entra groups, Mitsui adds them to the Team and the pilot channel, Users A, B and C each ask the test questions in Teams]
---

## Story

As Mike (project manager), I want every pilot user enrolled and the User A, B and C permission results confirmed in Teams, so that the pilot can open on Dec 14 with permissions proven.

## Context

Task list Week 4, Thu Dec 10 (confirm the 15 pilot users) and feature F7 criterion 5 (same results in Teams). The permission questions and expected results come from the F07-S05 test harness and `access_matrix_file`. The pilot opening on Dec 14 needs Mitsui's written agreement (RAID I-03); that is tracked in F13.

## Acceptance criteria

1. Given `pilot_users`, when checked against Entra and the Team, then every pilot user is in the right Entra group, the Team and the pilot channel.
   - verify: `scripts/check-pilot-enrolment.sh --env poc` exits 0. Script created by this story.
   - gate: Matt Schiefelbein and the Teams owner add the users.
2. Given Users A, B and C, when each asks the F07-S05 permission questions in the pilot channel, then the results match the expected table: A sees the unmasked column, B sees it masked, C gets no restricted tables.
   - verify: `scripts/test-bot.sh --env poc --case permissions` compares the saved channel answers with `access_matrix_file` and exits 0.
   - gate: each test user asks in Teams.
3. Given the pilot period, when the audit log is read, then each pilot user has asked at least one question.
   - verify: `scripts/check-pilot-enrolment.sh --env poc --case first-question` exits 0.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-22 | A+D | About 15 pilot users and a pilot lead | none |
| DEP-14 | D | Test users A, B, C and group membership | none |
| DEP-16 | A+C | Masked column and signed access matrix | none |

## Evidence

Enrolment check, channel answers and comparison output in `user-stories/evidence/F10/`.

## Status log

- 2026-12-05: created
