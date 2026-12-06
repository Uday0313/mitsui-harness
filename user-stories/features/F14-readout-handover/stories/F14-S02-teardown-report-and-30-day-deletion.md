---
id: F14-S02
feature: F14
title: Extend teardown to the InfoSec Q12 deletion and teardown report
tier: build
executor: agent
owner: Venkat
repo: project-mep-AWS-Code
status: ready
sow: D11
due: 2026-12-17
blocked_by: []
depends_on_stories: [F02-S05]
params: [secret_dms_mepwell, secret_dms_sdedbprod, secret_dms_meps_aries, secret_bot_client, staging_retention_days]   # proposed: post_poc_decision
human_gates: []
---

## Story

As Venkat (DevOps), I want the teardown script to delete the copied data, staging files and secrets, disable the bot endpoint, and write a teardown report, so that a Mitsui tear-down decision meets InfoSec Q12 within 30 days.

## Context

InfoSec Q12 (2026-12-03): tear-down deletes copied data, staging files and secrets within 30 days, with a teardown report listing each resource deleted or disabled and the date. The VPN (Q3), the read-only SQL login (Q5) and the bot endpoint (Q10) are disabled unless Mitsui keeps them. F02-S05 built the baseline teardown in the Infrastructure repository and must leave the landing zone intact; this story covers the project resources in the Code repository (`scripts/teardown.ts`). The VPN is disabled through the Infrastructure teardown; the SQL login is disabled by Mitsui DBAs, so the report lists it as a Mitsui action. Nothing runs against the POC until Mitsui decides (F14-S05).

## Acceptance criteria

1. Given a dry run, when the teardown runs with `--dry-run`, then it lists every project resource it would delete or disable: S3 Tables data, staging bucket objects, DMS secrets, bot client secret, DMS tasks, bot endpoint and Gateway.
   - verify: `npm test -- teardown` passes, including a case asserting the full resource list. Tests created by this story.
2. Given a real run in a test account, when it finishes, then each resource is gone or disabled and the landing zone and baseline SSM values are untouched.
   - verify: `scripts/teardown.ts --account test` then `scripts/teardown-verify.ts --account test` exit 0.
3. Given any run, when it finishes, then it writes a teardown report with one row per resource: name, action (deleted or disabled), date and result, plus rows for Mitsui actions (VPN, SQL login).
   - verify: the test asserts the report file exists and has one row per resource.
4. Given a resource Mitsui keeps, when it is listed in a keep file, then the script skips it and the report says "kept by Mitsui".
   - verify: `npm test -- teardown` includes a keep-file case.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-28 | A+C | Keep, pause or tear-down decision | Dry run only |

## Evidence

Test output; teardown report from the test-account run in `user-stories/evidence/F14/teardown/`.

## Status log

- 2026-12-05: created
