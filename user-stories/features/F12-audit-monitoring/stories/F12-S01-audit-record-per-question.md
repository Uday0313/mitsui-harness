---
id: F12-S01
feature: F12
title: Write one audit record per question that names the user in both identity modes
tier: build
executor: agent
owner: Venkat
repo: project-mep-AWS-Code
status: ready
sow: D8
due: 2026-12-07
blocked_by: []
depends_on_stories: [F08-S02, F09-S02, F09-S03]
params: [identity_mode, aws_home_region]
human_gates: []
---

## Story

As a Mitsui InfoSec reviewer, I want one audit record per question that shows the named user, the question, each tool call, the SQL, the time and the row count, so that any answer can be traced to a person.

## Context

Task list Week 4, Mon Dec 7: turn on the audit trail. Workflow steps A1 and A2 in `adr/WDA-POC-Data-Workflow.md`. A correlation ID set by the assistant runs through every tool call, so the record can be joined from AgentCore Observability and tool logs. DEP-27: `identity_mode` defaults to `group_fallback` (decided 2026-12-05). In that mode Athena sees a group role, so the user name must come from the token claims at the assistant and tool layer.

Out of scope: KMS and retention (F12-S02), dashboards (F12-S03).

## Acceptance criteria

1. Given a question answered through the assistant, when it completes, then one audit record exists with user, question text, every tool call, every SQL statement, start and end time, and row count, all sharing one correlation ID.
   - verify: `make test-audit` passes (unit and integration tests). Target created by this story.
2. Given `identity_mode: group_fallback`, when User A asks a question, then the record names User A from the token claims, not the group role.
   - verify: `scripts/test-audit.sh --env sandbox --mode group_fallback` exits 0. Script created by this story.
3. Given `identity_mode: propagated`, when User A asks a question, then the record names User A, and it matches the Athena query history.
   - verify: `scripts/test-audit.sh --env sandbox --mode propagated` exits 0.
4. Given a refused write attempt, when Policy refuses it, then the audit record shows the refusal and the SQL that was refused.
   - verify: `scripts/test-audit.sh --env sandbox --case refusal` exits 0.
5. Given a correlation ID, when an operator queries for it, then the full record is returned by one saved CloudWatch Logs Insights query.
   - verify: `scripts/test-audit.sh --env sandbox --case query` exits 0.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-27 | E | Identity mode | `group_fallback` (decided 2026-12-05), `propagated` behind the switch |
| DEP-24 | A | Logging policy | Approved 2026-12-03 (InfoSec Q9) |

## Evidence

Test output in `user-stories/evidence/F12/`.

## Status log

- 2026-12-05: created
