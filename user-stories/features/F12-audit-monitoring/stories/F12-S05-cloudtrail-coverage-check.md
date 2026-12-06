---
id: F12-S05
feature: F12
title: Verify CloudTrail captures Athena, Lake Formation and DMS in Log Archive
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Infrastructure
status: blocked
sow: D8
due: 2026-12-11
blocked_by: [DEP-02]
depends_on_stories: [F02-S09]
params: [aws_home_region]
human_gates: [Mitsui confirms the organization trail delivers to the Log Archive account (707641390779)]
---

## Story

As a Mitsui InfoSec reviewer, I want proof that CloudTrail records Athena, Lake Formation and DMS activity from the POC account and stores it in the Log Archive account, so that the audit trail does not depend on application logs alone.

## Context

Task list Week 4, Fri Dec 11: review the audit trail for gaps. The organization trail is run by Mitsui's Control Tower (RAID D-14). This story verifies it and adds checks; it does not create or change a trail. Read-only calls from the POC account plus a Mitsui confirmation for the Log Archive side.

## Acceptance criteria

1. Given the POC account, when the check script runs, then it finds an organization trail that is logging, multi-Region and delivering to a bucket outside the POC account.
   - verify: `scripts/check-cloudtrail.sh --env poc --case trail` exits 0. Script created by this story.
2. Given a test Athena query, a Lake Formation permission read and a DMS describe call, when made from the POC account, then each event appears in CloudTrail event history within 15 minutes.
   - verify: `scripts/check-cloudtrail.sh --env poc --case events` exits 0.
3. Given the Log Archive account, when Mitsui checks the trail bucket, then the same events are present there.
   - gate: Mitsui confirms in writing with a screenshot or export.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-02 | D+B | Mitsui answers on the management account and Log Archive access | none |

## Evidence

Script output and Mitsui confirmation in `user-stories/evidence/F12/cloudtrail/`.

## Status log

- 2026-12-05: created
