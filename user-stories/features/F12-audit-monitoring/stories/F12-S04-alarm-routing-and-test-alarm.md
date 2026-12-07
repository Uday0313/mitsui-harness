---
id: F12-S04
feature: F12
title: Route alarms to the Mitsui distribution list and send a test alarm
tier: integrate
executor: mixed
owner: Venkat
repo: project-mep-AWS-Code
status: blocked
sow: D8
due: 2026-12-09
blocked_by: [DEP-24]
depends_on_stories: [F04-S07, F12-S03, F02-S16]
params: [alarm_distribution_list]
human_gates: [Each recipient on the Mitsui distribution list confirms the test alarm arrived, Venkat approves the deployment]
---

## Story

As a Mitsui operations contact, I want partial-load, error and throttling alarms to reach the Mitsui distribution list, so that problems are seen even during the holiday window.

## Context

Task list Week 4, Wed Dec 9 (routing) and Week 5, Tue Dec 15 (test alarm). Reuses the SNS topic from F04-S07; this story adds the assistant, tool and throttling alarms to it and deploys to the POC account. InfoSec Q9: alarms go to AWSMEP-Management@mitsui-ep.com.

## Acceptance criteria

1. Given the alarms as code, when synthesized, then the error, throttling and partial-load alarms all publish to the F04-S07 SNS topic subscribed by `alarm_distribution_list`.
   - verify: `make test-alarms` passes (synth assertions). Target created by this story.
2. Given the POC deployment, when the subscription is checked, then `alarm_distribution_list` is confirmed on the topic.
   - verify: `scripts/test-alarms.sh --env poc --case subscription` exits 0.
3. Given a test alarm, when it is triggered in the POC account, then every recipient on the list confirms it arrived.
   - verify: `scripts/test-alarms.sh --env poc --case send-test` exits 0.
   - gate: recipients confirm by email reply; the confirmation is saved.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-24 | A | Recipient confirmation | AWSMEP-Management@mitsui-ep.com (InfoSec Q9) |

## Evidence

Test output and recipient confirmations in `user-stories/evidence/F12/alarms/`.

## Status log

- 2026-12-05: created
