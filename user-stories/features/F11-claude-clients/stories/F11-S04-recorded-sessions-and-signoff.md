---
id: F11-S04
feature: F11
title: Record client sessions, run permission and write tests, get IT/PMO sign-off
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D7
due: 2026-12-09
blocked_by: [DEP-14, DEP-20]
depends_on_stories: [F11-S01, F11-S03, F07-S05, F08-S06, F02-S16]
params: [test_users, entra_groups, identity_mode]
human_gates: [Users A B and C sign in for the permission run, the IT/PMO lead signs off on the recorded sessions]
---

## Story

As the Mitsui IT/PMO lead, I want recorded sessions from Claude Code and Claude Desktop that show the four tools working, permissions enforced and writes refused, so that I can sign off D7.

## Context

Task list Week 4, Wed Dec 9 (first run) and Week 6, Wed Dec 23 (Mitsui IT/PMO lead runs the test). Reuses the F07-S05 permission test harness so results compare with Teams (F10-S05) and the Gateway (F07-S06). Feature criterion 1 is met by InfoSec Q11; this story checks the evidence is in the pack.

## Acceptance criteria

1. Given Claude Code and Claude Desktop each signed in as a `sg-wda-itpmo-tools` member, when list, describe, sample and SELECT are called, then each returns results and the session is recorded.
   - gate: the Integration & Test engineer records both sessions.
2. Given a user outside `sg-wda-itpmo-tools`, when they try either client, then the tools are refused.
   - verify: `scripts/test-client-entry.sh --env poc --case group` exits 0.
3. Given Users A, B and C, when the F07-S05 harness runs through each client, then results match the expected access matrix and the Teams results.
   - verify: `scripts/permission-test.sh --env poc --channel claude-code` and `--channel claude-desktop` exit 0.
   - gate: Users A, B and C sign in interactively. Tokens are never stored.
4. Given a write attempt (INSERT, UPDATE, DELETE, DROP) from each client, when sent, then it is refused and logged.
   - verify: `scripts/test-client-entry.sh --env poc --case write-refusal` exits 0.
5. Given the InfoSec Q11 approval, when the evidence pack is built, then `user-stories/evidence/infosec/approval-2026-12-03.md` is linked for feature criterion 1.
   - verify: `scripts/check-evidence-links.sh F11` exits 0. Script created by this story or reused from F13.
6. Given the recordings and test output, when reviewed, then the IT/PMO lead signs off.
   - gate: IT/PMO lead signs.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | D+B+A | Test users A, B, C and `sg-wda-itpmo-tools` | none |
| DEP-20 | C+E | IT/PMO lead and user list | none |
| DEP-27 | E | Identity mode | `group_fallback` (decided 2026-12-05, `propagated` behind the switch) |

## Evidence

Recordings, test output and the sign-off in `user-stories/evidence/F11/`.

## Status log

- 2026-12-05: created
