---
id: F13-S04
feature: F13
title: "Run the security tests: write refusal, unauthorized callers, no path"
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D9
due: 2026-12-15
blocked_by: [DEP-07, DEP-14]
depends_on_stories: [F08-S06, F07-S07, F10-S04, F03-S07]
params: [test_users]
human_gates: [Mitsui InfoSec and Network verify the results on Dec 22]
---

## Story

As Soma (solution architect), I want one repeatable security test run covering write refusal, unauthorized callers and the no-path check, so that Mitsui InfoSec and Network can verify criteria 2 and 4 from saved evidence.

## Context

Task list Week 5, Mon Dec 14 and Tue Dec 15; Week 6, Tue Dec 22 (Mitsui verifies). Covers E2E-4 and E2E-7. Reuses the write-refusal tests from F08-S04 and F07-S07 and the no-path evidence from F03-S07. It needs the deployed Gateway, bot endpoint and live network.

## Acceptance criteria

1. Given INSERT, UPDATE, DELETE, DROP, CREATE and a multi-statement write, when sent through the Gateway, then AgentCore Policy refuses each and logs the refusal.
   - verify: `scripts/test-security.sh --env poc --case write-policy` exits 0.
2. Given the same statements sent directly to Athena with Policy bypassed, when run, then Lake Formation refuses each.
   - verify: `scripts/test-security.sh --env poc --case write-lakeformation` exits 0.
3. Given calls to the Gateway and to `/api/messages` with no token, an expired token, a wrong audience and a bad signature, when sent, then both entry points reject every call.
   - verify: `scripts/test-security.sh --env poc --case unauthorized` exits 0.
4. Given the assistant and tool subnets, when a TCP connection to each SQL Server port is attempted, then it fails, and the route table and firewall exports from F03-S07 are linked.
   - verify: `scripts/test-security.sh --env poc --case no-path` exits 0.
5. Given the saved logs, when reviewed, then Mitsui InfoSec and Network sign the rows for criteria 2 and 4.
   - gate: Mitsui InfoSec and Network verify on Dec 22.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-07 | A+D | Live VPN and firewall export | none |
| DEP-14 | D+B+A | Test user tokens | none |

## Evidence

`user-stories/evidence/F13/security/` (test output, refusal logs, linked F03-S07 exports).

## Status log

- 2026-12-05: created
