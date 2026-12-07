---
id: F10
title: Microsoft Teams channel bot
sow: D6
due: 2026-12-08
status: draft
depends_on_features: [F6, F9]
blocked_by: [DEP-14, DEP-18, DEP-19, DEP-22]
---

## Description

An Azure Bot (single tenant) in Mitsui's Azure subscription, a bot messaging endpoint behind AWS WAF that validates the Bot Framework JWT, and a Teams app installed in one pilot channel. Answers are a short table plus the SQL. Typical answers arrive within 60 seconds.

Source: `WDA-POC-Feature-List.md`, F10, Section 5 gap 7 and Section 6 (bot endpoint compute: API Gateway REST API with AWS WAF, forwarding `/api/messages` to a Lambda that validates the Bot Framework JWT and calls AgentCore Runtime). InfoSec Q10 (2026-12-03) approved one internet-facing bot endpoint with AWS WAF managed rules and a rate limit, removed at POC end unless Mitsui keeps it.

## Feature-level acceptance criteria

| # | Criterion | Covered by |
|---|---|---|
| 1 | Test in Web Chat returns an answer. | F10-S03, F10-S04 |
| 2 | After the app is installed in the pilot channel, a Mitsui test user asks a question and receives a table plus SQL in the channel. | F10-S02, F10-S04 |
| 3 | A POST to `/api/messages` with an invalid or missing Bot Framework JWT is rejected before it reaches the assistant. The endpoint has AWS WAF managed rules and a rate limit (InfoSec Q10). | F10-S01, F10-S04 |
| 4 | The answer reflects the asker's permissions: User C gets no restricted tables. | F10-S02, F10-S05 |
| 5 | The median and typical (for example p90) latency for the frozen question set is under 60 seconds, shown in the dashboard report. | F10-S02 (answer handling within 60 s), F12-S03 (dashboard), F13-S07 (latency report) |
| 6 | All 15 pilot users are in the Entra groups, the Team and the pilot channel, and each completes at least one question. | F10-S05 |

## Stories

| ID | Title | Tier | Executor | Blocked by | Status |
|---|---|---|---|---|---|
| [F10-S01](stories/F10-S01-bot-endpoint-waf-and-jwt.md) | Build the bot messaging endpoint with WAF and Bot Framework JWT validation | build | agent | none | ready |
| [F10-S02](stories/F10-S02-bot-to-assistant-bridge.md) | Bridge Teams messages to the assistant with the user's identity | build | agent | none | ready |
| [F10-S03](stories/F10-S03-azure-bot-and-teams-app-package.md) | Create the Azure Bot resource and the Teams app package | integrate | mixed | DEP-18, DEP-14 | blocked |
| [F10-S04](stories/F10-S04-deploy-bot-web-chat-and-pilot-channel.md) | Deploy the endpoint, test in Web Chat and install in the pilot channel | integrate | mixed | DEP-18, DEP-19 | blocked |
| [F10-S05](stories/F10-S05-pilot-users-and-teams-permission-check.md) | Enrol the pilot users and check User A, B and C results in Teams | integrate | mixed | DEP-22, DEP-14 | blocked |

## Open points

- Feature List Section 5 gap 7 (RAID I-07): the endpoint must be public and WAF-protected, outside the private subnets. The diagram should label it that way.
- Gap 8 (RAID I-08): if the bridge Lambda runs in the VPC, it needs an AgentCore interface endpoint. F10-S01 keeps the Lambda outside the VPC unless F08-S05 records that the endpoint exists. The Lambda has no route to the source databases either way.
- F10-S03 was planned for Thu Dec 3 (task list Week 3) and is late: DEP-18 (Azure subscription and admin) is still open.
- DEP-19 (Teams admin approval for one pilot channel) missed its SOW date of Mon Nov 30. Record the slip in the RAID log with date and cause (F01-S06).
- The Teams path calls the Gateway through the assistant runtime. F08-S03 restricts the client entry point to `sg-wda-itpmo-tools` (InfoSec Q11); that rule must not block Teams users (see the F08-S03 status log).
- Code repository deployment goes through GitHub Actions OIDC (story F02-S16). F10-S04 depends on it.
- Proposed new parameters, not yet in `config/parameters.md`: `bot_waf_rate_limit` (requests per 5 minutes per IP, proposed 300), `azure_bot_app_id` (WDA-TeamsBot app ID), `teams_pilot_channel` (Team and channel name).
