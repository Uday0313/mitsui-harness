---
id: F10-S01
feature: F10
title: Build the bot messaging endpoint with WAF and Bot Framework JWT validation
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D6
due: 2026-12-08
blocked_by: []
depends_on_stories: []
params: [entra_tenant_id, secret_bot_client, aws_home_region]   # bot_waf_rate_limit and azure_bot_app_id are proposed
human_gates: []
---

## Story

As Soma (solution architect), I want `/api/messages` served by API Gateway (REST API) with AWS WAF and a Lambda that validates the Bot Framework JWT, so that only genuine Teams traffic reaches the assistant.

## Context

Task list Week 4, Tue Dec 8. Feature List Section 6: WAF attaches to API Gateway REST APIs but not to Lambda function URLs. InfoSec Q10: one internet-facing endpoint, AWS WAF managed rules and a rate limit, removed at POC end unless Mitsui keeps it. The Lambda checks the token signature against the Bot Framework OpenID metadata, the issuer, the audience (the WDA-TeamsBot app ID) and the expiry. The bot client secret is read from `secret_bot_client` by name only. Out of scope: calling the assistant (F10-S02) and the Azure Bot resource (F10-S03).

## Acceptance criteria

1. Given the bot stack, when synthesized, then it has an API Gateway REST API with one POST `/api/messages` route, a WAF web ACL with AWS managed rule groups and a rate-based rule, and access logging on.
   - verify: `make test-bot` passes the synth assertions. Target created by this story.
2. Given requests with no token, a bad signature, a wrong issuer, a wrong audience and an expired token, when the Lambda validates them, then each returns 401 and the assistant is not called.
   - verify: `make test-bot` passes the JWT-negative tests.
3. Given a token signed with a test key that matches the configured metadata, when validated, then the request is accepted.
   - verify: `make test-bot` passes the JWT-positive test.
4. Given the stack, when synthesized, then the endpoint is tagged for removal at POC end and the teardown script lists it.
   - verify: `make test-bot` passes the teardown-tag test.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | A | WDA-TeamsBot app ID and tenant ID | Test app ID and test signing key |
| DEP-18 | D | Azure Bot resource | none needed for the build |

## Evidence

Test output.

## Status log

- 2026-12-05: created
