---
id: F11-S02
feature: F11
title: Write the Claude Code and Claude Desktop setup guides
tier: build
executor: agent
owner: Soma
repo: planning
status: ready
sow: D7
due: 2026-12-09
blocked_by: []
depends_on_stories: [F08-S01]
params: [entra_tenant_id, wda_api_audience, secret_wda_clients_id, bedrock_model_id, claude_desktop_users]
human_gates: []
---

## Story

As an IT/PMO user, I want a short setup guide for Claude Code and for Claude Desktop, so that I can add the Gateway, sign in with my Entra account and use the four tools without help.

## Context

Task list Week 4, Wed Dec 9. InfoSec Q11: Claude Code runs on Mitsui-managed laptops and uses Claude on Bedrock; Claude Desktop runs only on the Mitsui Claude Team plan with the Gateway as a custom connector, never a personal account. Sign-in uses the pre-registered WDA-Clients app because Entra has no dynamic client registration. Values come from `config/parameters.md` placeholders until DEP-14 is resolved.

## Acceptance criteria

1. Given the guides, when reviewed, then each covers prerequisites, adding the Gateway as an MCP server, Entra sign-in with MFA, a test call to each of the four tools, and what to do when sign-in fails.
   - verify: `scripts/check-doc-sections.sh docs/clients/claude-code.md docs/clients/claude-desktop.md` exits 0. Script created by this story.
2. Given the Claude Code guide, when read, then it configures Claude on Bedrock with `bedrock_model_id` and states the guide applies only to Mitsui-managed laptops.
   - verify: the check script confirms both statements.
3. Given the Claude Desktop guide, when read, then it states the Team plan only, the Development Partner Program off, and no personal accounts.
   - verify: the check script confirms all three statements.
4. Given both guides, when searched, then they contain no secret values, only Secrets Manager names and parameter names.
   - verify: `scripts/check-doc-sections.sh --no-secrets` exits 0.
5. Given the guides, when complete, then Soma approves them for the F11-S03 sign-in test.
   - gate: Soma approves.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | A | Tenant ID, WDA-API audience, WDA-Clients client ID | Values in `config/parameters.md` |
| DEP-20 | C+E | Named Claude Desktop users | `claude_desktop_users` (Noah Jackson only) |

## Evidence

The two guides in `docs/clients/` and the check output in `user-stories/evidence/F11/`.

## Status log

- 2026-12-05: created
