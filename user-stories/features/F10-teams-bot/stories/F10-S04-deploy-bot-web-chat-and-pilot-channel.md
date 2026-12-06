---
id: F10-S04
feature: F10
title: Deploy the endpoint, test in Web Chat and install in the pilot channel
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D6
due: 2026-12-08
blocked_by: [DEP-18, DEP-19]
depends_on_stories: [F10-S01, F10-S02, F10-S03, F09-S06, F02-S16]
params: [entra_tenant_id, secret_bot_client, test_users]   # bot_waf_rate_limit and teams_pilot_channel are proposed
human_gates: [Soma confirms the InfoSec Q10 conditions by email to Matt Schiefelbein before the endpoint goes live, Soma approves the deployment, Teams admin approves the app for the pilot channel, a Mitsui test user asks a question in the channel]
---

## Story

As Soma (solution architect), I want the bot endpoint deployed to the POC account, tested in Web Chat and installed in the pilot channel, so that pilot users can ask questions in Teams.

## Context

Task list Week 4, Tue Dec 8. Deployment goes through the Code repository's GitHub Actions OIDC workflow (F02-S16). After deploy, the Azure admin sets the bot's messaging endpoint to the API Gateway URL. InfoSec Q2: CapNexus confirms by email how each condition is met before the gate it affects, here the WAF managed rules and rate limit (Q10).

## Acceptance criteria

1. Given the POC deployment, when checked, then the WAF web ACL with managed rules and the rate-based rule is attached to the `/api/messages` stage.
   - verify: `scripts/test-bot.sh --env poc --case waf` exits 0. Script created by this story.
2. Given POSTs with no token and with an invalid token, when sent to the POC endpoint, then each is rejected and the assistant runtime logs no call.
   - verify: `scripts/test-bot.sh --env poc --case auth-negative` exits 0.
3. Given the Azure Bot with the endpoint set, when a question is sent in Test in Web Chat, then an answer comes back.
   - gate: Soma runs Web Chat and saves a screenshot.
4. Given the app installed in the pilot channel, when a Mitsui test user asks a question, then a table plus SQL appears in the channel.
   - gate: Teams admin approves the app; a Mitsui test user asks and confirms.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-18 | D | Azure Bot resource (F10-S03) | none |
| DEP-19 | C | Teams admin approval for one pilot channel | none |
| DEP-05 | C | InfoSec Q10 condition confirmation email | none |

## Evidence

Test output, Web Chat screenshot, channel screenshot and the condition email in `user-stories/evidence/F10/`.

## Status log

- 2026-12-05: created. DEP-19 missed its SOW date (Nov 30).
