---
id: F12-S02
feature: F12
title: Turn on Bedrock invocation logging and AgentCore Observability with KMS, retention and restricted readers
tier: build
executor: agent
owner: Venkat
repo: project-mep-AWS-Code
status: ready
sow: D8
due: 2026-12-09
blocked_by: []
depends_on_stories: [F02-S03, F02-S13, F12-S01]
params: [log_retention_bedrock_invocation, log_retention_audit, log_reader_principals, aws_home_region]
human_gates: []
---

## Story

As a Mitsui InfoSec reviewer, I want the Bedrock invocation log, AgentCore Observability and project log groups encrypted with the customer-managed KMS key, kept for the agreed time and readable only by the named group, so that logs holding business data are protected.

## Context

Task list Week 4, Wed Dec 9. InfoSec Q9 (2026-12-03): Bedrock invocation logs until 90 days after POC end; CloudTrail, AgentCore Observability and DMS logs for the POC plus 1 year; log access through a named Entra group; log-bucket access logged by CloudTrail. The KMS key comes from the baseline (F02-S03) through the baseline contract (F02-S13). The Code repository reads it; it does not create a key.

## Acceptance criteria

1. Given the logging stack as code, when synthesized, then Bedrock model invocation logging is on, delivered to an S3 bucket and log group encrypted with the baseline KMS key.
   - verify: `make test-logging` passes (synth assertions). Target created by this story.
2. Given AgentCore Observability, tool and DMS log groups, when synthesized, then each uses the baseline KMS key.
   - verify: `make test-logging` asserts the KMS key on every project log group.
3. Given retention settings, when synthesized, then the Bedrock invocation log uses `log_retention_bedrock_invocation` and the other logs use `log_retention_audit`.
   - verify: `make test-logging` asserts both values.
4. Given the log bucket and log groups, when synthesized, then read access is granted only to `log_reader_principals` and CapNexus deployment roles, and S3 data events for the log bucket are logged.
   - verify: `make test-logging` asserts the policies; cdk-nag passes with no new suppressions.
5. Given the runbook, when this story is done, then the retention values and the log reader group are recorded for F14-S01.
   - verify: `scripts/check-runbook-entry.sh logging` exits 0. Script created by this story or reused from F14.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-24 | A | Entra group for log readers | `log_reader_principals` placeholder (the answer gave AWSMEP-Management@mitsui-ep.com, a mail address) |

## Evidence

Synth and test output in `user-stories/evidence/F12/`.

## Status log

- 2026-12-05: created
