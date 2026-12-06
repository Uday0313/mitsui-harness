---
id: F09-S06
feature: F9
title: Deploy the assistant to the POC account and get first answers
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D6
due: 2026-12-07
blocked_by: [DEP-06, DEP-14]
depends_on_stories: [F09-S01, F09-S02, F09-S03, F09-S04, F09-S05, F08-S06, F02-S16]
params: [bedrock_model_id, identity_mode, entra_issuer_url, wda_api_audience, test_users, question_set_file]
human_gates: [Soma approves the deployment, User A signs in for the test]
---

## Story

As Soma (solution architect), I want the assistant deployed to the POC account against the deployed Gateway and real tables, so that the Teams bot (F10) and the evaluation (F13) have a working assistant.

## Context

Task list Week 4, Mon Dec 7. Only config changes from the sandbox build: model, issuer, audience, identity mode. Deployment goes through the Code repository's GitHub Actions OIDC workflow (F02-S16). Live Claude calls need the Bedrock quota restored (RAID I-17).

## Acceptance criteria

1. Given the POC config, when the workflow deploys, then the runtime uses `bedrock_model_id` and the deployed Gateway.
   - verify: `scripts/test-assistant.sh --env poc --case config` exits 0.
2. Given User A's token, when a single-database question is asked, then the answer is a table plus the SQL that ran.
   - verify: `scripts/test-assistant.sh --env poc --case single-db` exits 0.
   - gate: User A signs in interactively. The token is never stored.
3. Given User A's token, when a cross-database question from the draft question set is asked, then the SQL joins through the crosswalk.
   - verify: `scripts/test-assistant.sh --env poc --case cross-db` exits 0.
4. Given a request to delete rows for a well, when asked, then the answer refuses and Athena query history shows no write.
   - verify: `scripts/test-assistant.sh --env poc --case write-refusal` exits 0.
5. Given the questions above, when the audit log is checked, then each tool call is tied to User A, not a service identity.
   - verify: `scripts/test-assistant.sh --env poc --case audit-user` exits 0.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-06 | A+D | Bedrock quota for Opus 5.5 restored (RAID I-17) | none |
| DEP-14 | D+B+A | Entra issuer, audience, User A | none |
| DEP-27 | E | Identity mode | `group_fallback` |
| DEP-13 | A | Crosswalk rules | Placeholder `crosswalk_rules` |

## Evidence

Test output and the prompt version in `user-stories/evidence/F09/`.

## Status log

- 2026-12-05: created. Blocked on RAID I-17 (quota 0), F08-S06 (Gateway not deployed) and F02-S16 (Code deploy path).
