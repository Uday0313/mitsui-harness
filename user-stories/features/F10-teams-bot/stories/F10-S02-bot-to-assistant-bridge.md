---
id: F10-S02
feature: F10
title: Bridge Teams messages to the assistant with the user's identity
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D6
due: 2026-12-08
blocked_by: []
depends_on_stories: [F10-S01, F09-S02, F09-S03]
params: [identity_mode, wda_api_audience, timeout_question_s]
human_gates: []
---

## Story

As a Mitsui pilot user, I want my question in the Teams channel answered as me, with a short table and the SQL, so that I see only what my groups allow.

## Context

Task list Week 4, Tue Dec 8. The bridge gets a WDA-API token for the asking user (Teams SSO through the WDA-TeamsBot app) and passes it to the assistant (F09-S03). The answer is sent as an Adaptive Card: a table of at most the row limit plus the SQL. Teams expects a reply quickly, so the bridge sends a typing indicator, acknowledges at once and posts the answer as a proactive message when it is ready, within `timeout_question_s`. Works in both `identity_mode` values.

## Acceptance criteria

1. Given a Teams activity from a user, when the bridge runs, then the assistant is called with that user's token and the user's Entra object ID is logged.
   - verify: `make test-bot` passes the identity tests.
2. Given an assistant answer, when formatted, then the card has a table and the SQL, and long tables are cut to the row limit with a note.
   - verify: `make test-bot` passes the card-format tests.
3. Given an assistant that takes 40 seconds, when a question arrives, then the bridge acknowledges within 5 seconds and posts the answer when ready.
   - verify: `make test-bot` passes the slow-answer test.
4. Given a user whose token cannot be obtained, when a question arrives, then the bridge replies with a sign-in prompt and does not call the assistant.
   - verify: `make test-bot` passes the no-token test.
5. Given an assistant that passes `timeout_question_s`, when the limit is reached, then the user gets a timeout message.
   - verify: `make test-bot` passes the timeout test.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | A | WDA-TeamsBot SSO setup | Stubbed token service |
| DEP-27 | E | Identity mode | `group_fallback` |

## Evidence

Test output.

## Status log

- 2026-12-05: created
