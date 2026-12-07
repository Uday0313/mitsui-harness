---
id: F11-S03
feature: F11
title: Test sign-in from a Mitsui-managed laptop and resolve Conditional Access issues
tier: integrate
executor: mixed
owner: Soma
repo: planning
status: blocked
sow: D7
due: 2026-12-09
blocked_by: [DEP-14, DEP-15, DEP-20]
depends_on_stories: [F06-S08, F11-S02, F08-S06]
params: [entra_tenant_id, secret_wda_clients_id, claude_desktop_users, entra_client_token_lifetime_max]
human_gates: [A sg-wda-itpmo-tools member signs in on a Mitsui-managed laptop, Matt Schiefelbein resolves any blocking Conditional Access policy, Noah Jackson names who adds the custom connector on the Claude Team plan]
---

## Story

As Soma (solution architect), I want an IT/PMO user to sign in through Entra from Claude Code and Claude Desktop on a Mitsui-managed laptop, so that Conditional Access or proxy problems are found and fixed before the recorded sessions.

## Context

Task list Week 4, Wed Dec 9: the Integration & Test engineer tests sign-in and sends problems to Matt Schiefelbein. DEP-15: policies assigned by group can block loopback or device-code sign-in. F06-S08 reviews the policy list. The Claude Desktop custom connector is added on the Mitsui Claude Team plan; who does this is not yet recorded.

## Acceptance criteria

1. Given a `sg-wda-itpmo-tools` member on a Mitsui-managed laptop, when they sign in from Claude Code using the F11-S02 guide, then Entra prompts for MFA and the Gateway lists the four tools.
   - gate: the user signs in; the Integration & Test engineer records the result.
2. Given the same user, when they sign in from Claude Desktop on the Team plan, then Entra prompts for MFA and the custom connector lists the four tools.
   - gate: the user signs in; the Team plan admin has added the connector.
3. Given an issued WDA-Clients token, when decoded without storing it, then its lifetime is at most `entra_client_token_lifetime_max`.
   - verify: `scripts/check-token-lifetime.sh` run by the user on the laptop prints PASS. Script created by this story; it prints the lifetime only, never the token.
4. Given any failed sign-in, when it occurs, then the failed sign-in log and policy name are sent to Matt Schiefelbein, and the resolution is recorded.
   - gate: Matt Schiefelbein confirms the fix or the accepted workaround.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | D+B+A | WDA-Clients app and `sg-wda-itpmo-tools` membership | none |
| DEP-15 | D | Conditional Access policy list | none |
| DEP-20 | C+E | IT/PMO user list and device readiness | `claude_desktop_users` (Noah Jackson only) |

## Evidence

Sign-in results and any Conditional Access fixes in `user-stories/evidence/F11/sign-in-2026-12-09.md`.

## Status log

- 2026-12-05: created
