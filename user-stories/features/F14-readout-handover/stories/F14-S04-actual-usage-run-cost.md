---
id: F14-S04
feature: F14
title: Produce the run-cost estimate from actual usage
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D10
due: 2026-12-24
blocked_by: []
depends_on_stories: [F02-S04]
params: [aws_home_region, budget_monthly_usd]
human_gates: []
---

## Story

As Soma (solution architect), I want a script that turns the POC account's actual cost and usage into a monthly run-cost estimate, so that the readout states what keeping the assistant would cost.

## Context

Task list Week 5, Thu Dec 17 (draft) and Week 6, Thu Dec 24 (readout). Builds on `adr/WDA-POC-AWS-Run-Cost-Estimate.md` (planning estimate about 161 to 1,282 USD for the POC). The script reads Cost Explorer for the POC account by service, separates one-time build costs from recurring costs, and projects a monthly figure for keep and pause. It runs read-only; the real numbers come from a human run in the POC account.

## Acceptance criteria

1. Given Cost Explorer data, when the script runs, then it outputs cost by service for the POC period and a projected monthly cost for keep and for pause.
   - verify: `npm test -- run-cost` passes against recorded Cost Explorer fixtures. Tests and fixtures created by this story.
2. Given the planning estimate, when the report is produced, then each service row shows estimate versus actual and the difference.
   - verify: the test asserts the comparison columns.
3. Given the IAM role used, when the script runs, then it calls only read actions (`ce:Get*`).
   - verify: a test asserts no other AWS action is called.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| none | | Read access to Cost Explorer in the POC account for the human run | Fixtures |

## Evidence

Report in `user-stories/evidence/F14/run-cost/`.

## Status log

- 2026-12-05: created
