---
id: F11-S01
feature: F11
title: Restrict the client entry point to IT/PMO tokens with short lifetime and a per-user rate limit
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D7
due: 2026-12-09
blocked_by: []
depends_on_stories: [F08-S03, F08-S04]
params: [entra_groups, entra_client_token_lifetime_max, wda_api_audience, secret_wda_clients_id]
human_gates: []
---

## Story

As Soma (solution architect), I want the Claude Code and Claude Desktop entry point to accept only short-lived WDA-API tokens from `sg-wda-itpmo-tools` members and to rate-limit each user, so that the InfoSec Q11 conditions hold for the internet-reachable path.

## Context

Task list Week 4, Wed Dec 9. InfoSec Q11 (2026-12-03). F08-S03 already builds the Gateway, its JWT authorizer for the WDA-API audience and WAF. This story adds only the client entry-point rules. It must not change the Teams path: see the open question in the F08-S03 status log. Build the rules on a separate client entry point (proposed) or as a client-only authorizer rule, whichever Soma approves.

Out of scope: the Gateway itself (F08-S03), the POC deployment (F08-S06), client setup (F11-S02).

## Acceptance criteria

1. Given the client entry point as code, when synthesized, then it requires the `sg-wda-itpmo-tools` group claim, the WDA-API audience and a token lifetime of at most `entra_client_token_lifetime_max`.
   - verify: `make test-client-entry` passes (synth assertions). Target created by this story.
2. Given sandbox tokens for a user in `sg-wda-itpmo-tools` and a user outside it, when each lists tools, then the first succeeds and the second is refused before any tool runs.
   - verify: `scripts/test-client-entry.sh --env sandbox --case group` exits 0. Script created by this story.
3. Given a sandbox token with a lifetime above `entra_client_token_lifetime_max`, when presented, then it is refused.
   - verify: `scripts/test-client-entry.sh --env sandbox --case lifetime` exits 0.
4. Given one user sending requests above the per-user rate limit, when the limit is passed, then further requests get HTTP 429 and other users are not affected.
   - verify: `scripts/test-client-entry.sh --env sandbox --case rate-limit` exits 0.
5. Given a Teams-path call through the assistant runtime, when it reaches the Gateway, then it is not refused by the client group rule.
   - verify: `scripts/test-client-entry.sh --env sandbox --case teams-path-unaffected` exits 0.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | D+B+A | `sg-wda-itpmo-tools` group and WDA-Clients app | Sandbox OIDC provider with a test group claim |
| DEP-15 | D | Token lifetime and MFA rules | `entra_client_token_lifetime_max` = 1 hour (InfoSec Q11) |

## Evidence

Test output in `user-stories/evidence/F11/`.

## Status log

- 2026-12-05: created
