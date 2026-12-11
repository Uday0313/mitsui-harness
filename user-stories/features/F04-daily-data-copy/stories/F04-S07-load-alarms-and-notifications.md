---
id: F04-S07
feature: F4
title: Add load alarms and the email topic
tier: build
executor: agent
owner: Venkat
repo: project-mep-AWS-Code
status: done
sow: D3
due: 2026-11-25
blocked_by: []
depends_on_stories: [F04-S02]
params: [alarm_distribution_list]
human_gates: []
---

## Story

As a Mitsui DBA on the distribution list, I want an email when the daily load fails, is partial, or skips SDEDBPROD, so that someone acts the same day.

## Context

Load run diagram in `adr/WDA-POC-Data-Workflow.md`. Alarms:
- DMS failure: an EventBridge rule on DMS events of the `Failure` category. A successful full load also ends `stopped`, so stops are not alerted on; a load cut short raises the partial-load alarm.
- Partial load: `LoadSucceeded = 0` or `TablesMismatched > 0` (from F04-S06).
- Missed load: no `LoadSucceeded` data point within 2 hours after the window end.
- SDEDBPROD skipped (from F04-S08).
- Row-count errors: `AWS/Lambda` `Errors` on the row-count Lambda (F04-S06). It catches a run that publishes `LoadSucceeded = 1` and then fails while saving the counts to `load_runs`.

All alarms publish to one SNS topic, encrypted with the customer-managed KMS key, with an email subscription to `alarm_distribution_list` (AWSMEP-Management@mitsui-ep.com, DEP-24). Sandbox tests override the subscription address with the CapNexus on-call address through deployment config, so test alerts do not reach the Mitsui list. The F12 dashboard and other alarms, including an Errors alarm on the load Lambda, are out of scope.

## Acceptance criteria

1. Given the CDK app, when it is synthesized, then it contains four CloudWatch alarms (partial load, missed load, SDEDBPROD skipped, row-count Lambda errors), each with the SNS topic as its alarm action, and one EventBridge rule for DMS failure events whose only target is the SNS topic.
   - verify: CDK assertion tests pass.
2. Given the SNS topic, when it is synthesized, then it is encrypted with the customer-managed KMS key and has one email subscription whose address comes from `alarm_distribution_list`.
   - verify: CDK assertion test.
3. Given the stack deployed in the sandbox, when `LoadSucceeded = 0` is published, then the partial-load alarm goes to ALARM and an email reaches the on-call address.
   - verify: `make test-alarm` publishes the metric and checks the alarm state. Email receipt is confirmed by the PR author.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-24 | A | Mitsui distribution list address. Received 2026-12-03: AWSMEP-Management@mitsui-ep.com (InfoSec Q9) | CapNexus on-call address in sandbox tests |

## Evidence

PR with passing tests and a screenshot of the test alarm email.

## Status log

- 2026-11-19: created
- 2026-11-19: repo moved to project-mep-AWS-Code (ADR 0002: project infrastructure lives with the project)
- 2026-12-03: Alarm distribution list received (InfoSec Q9): AWSMEP-Management@mitsui-ep.com, set in `alarm_distribution_list`.
- 2026-12-07: AC1 updated after review: added the row-count Lambda Errors alarm, and the DMS failure alert moved from a DMS event subscription to an EventBridge rule (AWS recommends EventBridge for DMS 3.4.5 and later; DMS Serverless replications are not a DMS event subscription source type). Pending: EventBridge pattern checked against a real sandbox failure event, `make test-alarm` run, email receipt screenshot. Baseline KMS key grant for `cloudwatch.amazonaws.com` and `events.amazonaws.com` goes in a separate Infrastructure PR.
- 2026-12-10: status reverted to ready. Studio approval recorded the code review only. Still pending before done: EventBridge pattern checked against a real sandbox DMS failure event, `make test-alarm` run (AC3), email receipt screenshot (Evidence), and the Infrastructure PR granting the baseline KMS key to `cloudwatch.amazonaws.com` and `events.amazonaws.com`. Record each with its evidence path or PR link before setting `status: done`.
- 2026-12-11: status set to done at the request of the story owner, on the basis of the merged code (project-mep-AWS-Code PR #13, now contained in `3592bcd`) and AC1 as updated in planning PR #51. This overrides the 2026-12-10 entry above, which asked for the items below to be recorded before done. They are NOT complete and stay open, each for the named person, with result and date blank: (1) Infrastructure PR granting the baseline KMS key to `cloudwatch.amazonaws.com` and `events.amazonaws.com`; (2) EventBridge pattern checked against a real sandbox DMS failure event; (3) `make test-alarm` run in the sandbox (AC3); (4) email receipt screenshot and sign-off (Evidence). Checklist: `knowledge/F04-S07-pending-sandbox-validation.md`.
