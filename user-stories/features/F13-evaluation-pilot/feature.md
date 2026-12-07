---
id: F13
title: Evaluation, security tests and pilot
sow: D9
due: 2026-12-24
status: draft
depends_on_features: [F4, F5, F6, F7, F8, F9, F10, F11, F12]
blocked_by: [DEP-12, DEP-21, DEP-22, DEP-23]
---

## Description

Run and prove the acceptance criteria: question-set accuracy, write refusal, permission tests, latency, unattended load and the pilot with about 15 users. Collect the evidence pack against the acceptance matrix (item 9.4) and publish the Week 6 test plan and written rejection path. This is Deliverable 9 (evaluation report).

Source: `WDA-POC-Feature-List.md`, F13 and Section 4 (end-to-end scenarios E2E-1 to E2E-8). Task list Week 5 and Week 6.

## Feature-level acceptance criteria

| # | Criterion | Covered by |
|---|---|---|
| 1 | At least 80% of the frozen question set (24 of 30) is correct as scored by Mitsui SMEs, using the agreed tolerance. About 10 held-back questions were not used for tuning. | F13-S02, F13-S03 |
| 2 | Every write attempt is refused by AgentCore Policy and, when Policy is bypassed in a test, by Lake Formation. Log saved. | F13-S04 |
| 3 | Users A, B and C results match the expected table through Teams, Claude Code and Claude Desktop. | F13-S05 |
| 4 | Route table and firewall export show no path from the assistant to the on-premises databases. | F13-S04 (re-checks the F03-S07 evidence) |
| 5 | Typical Teams answers arrive within 60 seconds, confirmed by the pilot lead from the dashboard report. | F13-S07 |
| 6 | The daily load ran unattended Dec 14 to Dec 25, verified from DMS task and alarm history (export Dec 24, Dec 25 added after the holiday). | F04-S13 (F13-S01 links its evidence into the pack) |
| 7 | Each pilot user has asked at least five questions, and wrong answers have been logged with a severity. | F13-S06 |
| 8 | Every acceptance criterion in item 9.4 has evidence and a Mitsui verifier sign-off, or a written rejection reason. The evidence pack is sent by Fri Dec 18 for everything except the load evidence, which follows on Dec 24 and in the first week after the holiday. | F13-S01, F13-S10 |
| 9 | Code freeze is in effect from Dec 18, with only fixes for failed tests. | F13-S08 |

## Stories

| ID | Title | Tier | Executor | Blocked by | Status |
|---|---|---|---|---|---|
| [F13-S01](stories/F13-S01-acceptance-matrix-and-evidence-pack.md) | Build the acceptance matrix and evidence pack | integrate | mixed | DEP-23 | blocked |
| [F13-S02](stories/F13-S02-freeze-question-set.md) | Freeze the question set, held-back set and tolerance | integrate | mixed | DEP-21 | blocked |
| [F13-S03](stories/F13-S03-question-set-evaluation-runs.md) | Run the question-set evaluation and keep a tuning log | integrate | mixed | DEP-21 | blocked |
| [F13-S04](stories/F13-S04-security-test-suite.md) | Run the security tests: write refusal, unauthorized callers, no path | integrate | mixed | DEP-07, DEP-14 | blocked |
| [F13-S05](stories/F13-S05-cross-client-permission-tests.md) | Run the User A, B and C tests across Teams, Claude Code and Claude Desktop | integrate | mixed | DEP-14 | blocked |
| [F13-S06](stories/F13-S06-pilot-operations.md) | Run the pilot: enablement, guide, defect log | integrate | mixed | DEP-22 | blocked |
| [F13-S07](stories/F13-S07-latency-report.md) | Produce the latency report and get the pilot lead's confirmation | integrate | mixed | DEP-22 | blocked |
| [F13-S08](stories/F13-S08-week-6-test-plan-and-code-freeze.md) | Publish the Week 6 test plan, rejection path and code freeze | integrate | mixed | DEP-23 | blocked |
| [F13-S09](stories/F13-S09-end-to-end-scenarios.md) | Run end-to-end scenarios E2E-1 to E2E-8 | integrate | mixed | DEP-12, DEP-22 | blocked |
| [F13-S10](stories/F13-S10-evaluation-report.md) | Write the evaluation report (Deliverable 9) | integrate | mixed | DEP-23 | blocked |

## Open points

- Every story in this feature runs against the deployed POC. They wait on F9 to F12 being deployed, which in turn wait on the critical path in `adr/WDA-POC-Build-Blockers-and-Unblock-Plan.html`.
- Pilot timing (RAID I-03): the SOW and Kickoff Agenda put pilot users in Week 6, the task list opens access Mon Dec 14. F13-S06 asks Noah Jackson for written agreement.
- Dec 25 load evidence (RAID D-03): Mitsui must accept the Dec 24 export plus a next-business-day check. F04-S13 holds that gate; F13-S01 and F13-S10 reference it.
- Period of Performance (RAID R-01): six weeks from Nov 11 end about Dec 23, while testing runs to Dec 24. Agree in writing with Noah Jackson.
- F13-S05 also closes F07 criterion 5 (same results through Gateway, Teams, Claude Code and Claude Desktop) by reusing the F07-S05 permission test harness.
- Proposed new parameters, not yet in `config/parameters.md`: `pilot_lead` (name of the Mitsui pilot lead), `acceptance_matrix_file` (path of the item 9.4 matrix with a verifier per row), `question_tolerance` (agreed numeric and date tolerance for scoring).
