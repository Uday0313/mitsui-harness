---
id: F09-S03
feature: F9
title: Call the Gateway with the asking user's token
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D6
due: 2026-12-07
blocked_by: []
depends_on_stories: [F09-S02, F08-S03, F06-S04]
params: [identity_mode, entra_issuer_url, wda_api_audience]
human_gates: []
---

## Story

As Soma (solution architect), I want the assistant to call the Gateway with the asking user's WDA-API token, so that Lake Formation permissions and the audit log reflect the real person, not a shared service identity.

## Context

Feature F9 criterion 5. The caller (Teams bot or test client) passes the user's token to the runtime. The runtime forwards it to the Gateway on every tool call and never stores it. Decided 2026-12-05: build default `identity_mode: group_fallback`, `propagated` behind the switch. In `group_fallback`, the tools map the user's groups to a role (F08) and the user is still named in the audit record (F12). In the sandbox, use the sandbox OIDC provider.

## Acceptance criteria

1. Given a question with a user token, when the agent calls any tool, then the Gateway request carries that same token and no service credential.
   - verify: `make test-assistant` passes the token-forwarding tests.
2. Given a question with no token or an expired token, when it reaches the runtime, then no tool is called and the answer asks the user to sign in again.
   - verify: `make test-assistant` passes the missing-token tests.
3. Given `identity_mode` set to `group_fallback` and then to `propagated`, when a sandbox question runs for two different sandbox users, then each tool call is logged with the right user in both modes.
   - verify: `scripts/test-assistant.sh --env sandbox --case identity` exits 0. Script created by this story.
4. Given the runtime logs, when searched, then no token value appears.
   - verify: `scripts/test-assistant.sh --env sandbox --case no-token-in-logs` exits 0.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-27 | E | Identity mode | `group_fallback` (decided 2026-12-05), `propagated` behind the switch |
| DEP-14 | A | Issuer URL and audience | Sandbox OIDC provider |

## Evidence

Test output.

## Status log

- 2026-12-05: created
