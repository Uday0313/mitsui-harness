---
id: F10-S03
feature: F10
title: Create the Azure Bot resource and the Teams app package
tier: integrate
executor: mixed
owner: Soma
repo: planning
status: blocked
sow: D6
due: 2026-12-03
blocked_by: [DEP-18, DEP-14]
depends_on_stories: [F06-S02]
params: [entra_tenant_id, secret_bot_client]   # azure_bot_app_id and teams_pilot_channel are proposed
human_gates: [Mitsui names the Azure admin and the subscription or resource group, Azure admin grants a CapNexus engineer rights to create the bot, Mitsui enters the bot client secret in Secrets Manager]
---

## Story

As Soma (solution architect), I want a single-tenant Azure Bot in Mitsui's Azure subscription and a Teams app package for the pilot channel, so that Teams can send messages to our endpoint.

## Context

Task list Week 3, Thu Dec 3 (item 7.1). The bot uses the WDA-TeamsBot app registration (F06-S02) and is single tenant. Its messaging endpoint is set to the deployed `/api/messages` URL in F10-S04. The Teams app manifest names the bot, the scopes (team, personal for sign-in), and the SSO resource for WDA-API. This story prepares the request, the manifest and a step-by-step guide; the Azure admin creates the resource.

## Acceptance criteria

1. Given the Azure subscription details, when the request is prepared, then it lists the resource group, bot name, single-tenant type and the WDA-TeamsBot app ID.
   - verify: `scripts/check-teams-package.sh --case request` exits 0 on `user-stories/evidence/F10/azure-bot-request.md`. Script created by this story.
2. Given the Teams app manifest, when validated, then it passes the manifest schema check and names the WDA-TeamsBot app ID and the WDA-API SSO resource.
   - verify: `scripts/check-teams-package.sh --case manifest` exits 0.
3. Given the Azure Bot resource, when created, then its app ID matches WDA-TeamsBot and the client secret is in Secrets Manager under `secret_bot_client`.
   - gate: Azure admin creates the resource and sends a screenshot; Mitsui enters the secret.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-18 | D | Azure admin, subscription or resource group, create rights | none |
| DEP-14 | D+B+A | WDA-TeamsBot app registration with admin consent | Test app ID in the manifest |

## Evidence

Request, manifest validation and resource screenshot in `user-stories/evidence/F10/`.

## Status log

- 2026-12-05: created. Planned for Thu Dec 3 (task list Week 3) and late: DEP-18 is still open. Escalate to Noah Jackson.
