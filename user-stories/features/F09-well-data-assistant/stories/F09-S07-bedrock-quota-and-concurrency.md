---
id: F09-S07
feature: F9
title: Get the Bedrock quota and test 15 concurrent users
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D6
due: 2026-12-11
blocked_by: [DEP-06]
depends_on_stories: [F09-S06]
params: [bedrock_model_id, pilot_users]
human_gates: [Mitsui (account owner) asks AWS to restore the Opus 5.5 and Sonnet 5.5 quotas, Soma approves the load test window]
---

## Story

As Soma (solution architect), I want the Bedrock quota confirmed and a 15-user concurrency test run, so that the pilot does not hit throttling.

## Context

Feature F9 criterion 6. RAID I-17: on 2026-12-04 the applied cross-Region tokens-per-minute quotas for Opus 5.5 (L-A4430697) and Sonnet 5.5 (L-94A31E46) were 0, and Service Quotas refused a self-service request. Mitsui, as account owner, asks AWS through the account team or a support case. The test sends 15 questions at once from the draft question set, three times. Due date set to the Week 4 exit (Dec 11) because it needs a deployed assistant.

## Acceptance criteria

1. Given the POC account, when the applied quotas are read, then the Opus 5.5 and Sonnet 5.5 cross-Region tokens-per-minute quotas are at least the AWS defaults.
   - verify: `scripts/check-bedrock-quota.sh --env poc` exits 0. Script created by this story.
   - gate: Mitsui requests the quota from AWS.
2. Given 15 concurrent questions, when run three times, then no Bedrock call returns a throttling error.
   - verify: `scripts/test-assistant.sh --env poc --case concurrency-15` exits 0.
3. Given the concurrency run, when finished, then the CloudWatch throttling metric for the model is 0 for the test window.
   - verify: `scripts/test-assistant.sh --env poc --case throttle-metric` exits 0.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-06 | A+D | Quota restored (RAID I-17) | none |

## Evidence

Quota output and the concurrency run in `user-stories/evidence/F09/`.

## Status log

- 2026-12-05: created. Blocked on RAID I-17 (quota 0, target 2026-12-09).
