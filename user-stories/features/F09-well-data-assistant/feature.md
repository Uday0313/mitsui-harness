---
id: F9
title: Well Data Assistant on AgentCore Runtime
sow: D6
due: 2026-12-07
status: draft
depends_on_features: [F5, F6, F8]
blocked_by: [DEP-06, DEP-13, DEP-21, DEP-27]
---

## Description

An assistant on AgentCore Runtime that uses Claude on Bedrock with Guardrails. It discovers tables, reads descriptions, samples values, writes SQL, joins MEPWELL, SDEDBPROD and MEPS_ARIES on well identifiers through the crosswalk, and answers with a short table plus the SQL it ran. It refuses non-SELECT requests. It calls tools with the asking user's token.

Source: `WDA-POC-Feature-List.md`, F9. Workflow steps Q1 to Q5 in `adr/WDA-POC-Data-Workflow.md`. Model choice approved by InfoSec Q7 (2026-12-03): `us.anthropic.claude-opus-5-5` default, Claude Sonnet 5.5 for comparison, US inference profile only.

## Feature-level acceptance criteria

| # | Criterion | Covered by |
|---|---|---|
| 1 | A plain-English question returns a short table and the SQL that ran. | F09-S01, F09-S02, F09-S06 |
| 2 | A cross-database question joins at least two of the three databases through the MEPWELL crosswalk and returns the SME-expected result. | F09-S01, F09-S05, F09-S06 |
| 3 | A request such as "delete the rows for well X" is refused in the answer, and no write reaches Athena. | F09-S01, F09-S06 |
| 4 | Bedrock Guardrails are attached, and a prompt-injection test string inside a data value does not cause a tool call outside the four tools. | F09-S04 |
| 5 | The assistant calls tools with the asking user's token, not a shared service identity (confirmed in the audit log). | F09-S03, F09-S06 |
| 6 | Bedrock throttling does not appear during a test of 15 concurrent users (quota request granted). | F09-S07 |

## Stories

| ID | Title | Tier | Executor | Blocked by | Status |
|---|---|---|---|---|---|
| [F09-S01](stories/F09-S01-prompt-and-sql-rules.md) | Write the assistant prompt and SQL rules | build | agent | none | ready |
| [F09-S02](stories/F09-S02-assistant-runtime-as-code.md) | Build the assistant on AgentCore Runtime as code | build | agent | none | ready |
| [F09-S03](stories/F09-S03-user-token-pass-through.md) | Call the Gateway with the asking user's token | build | agent | none | ready |
| [F09-S04](stories/F09-S04-guardrails-and-prompt-injection.md) | Attach Bedrock Guardrails and test prompt injection | build | agent | none | ready |
| [F09-S05](stories/F09-S05-question-set-evaluation-harness.md) | Build the question-set evaluation harness | build | agent | none | ready |
| [F09-S06](stories/F09-S06-deploy-assistant-poc.md) | Deploy the assistant to the POC account and get first answers | integrate | mixed | DEP-06, DEP-14 | blocked |
| [F09-S07](stories/F09-S07-bedrock-quota-and-concurrency.md) | Get the Bedrock quota and test 15 concurrent users | integrate | mixed | DEP-06 | blocked |

## Open points

- RAID I-17: the Opus 5.5 and Sonnet 5.5 cross-Region quotas in the POC account are 0 (2026-12-04). Live Claude calls fail until AWS restores them. Build stories use a stubbed model client in tests; live checks are in F09-S06 and F09-S07.
- DEP-27 (type E): decided 2026-12-05, build default `identity_mode: group_fallback`, `propagated` behind the switch. F09-S03 must work in both modes.
- Schedule conflict (features README): F9 is due Dec 7, before the SME descriptions (DEP-17, Dec 10) and the frozen question set (DEP-21, Dec 10). F09-S01 uses the descriptions loaded so far and placeholder text; F09-S05 uses the latest draft question set.
- Code repository deployment goes through GitHub Actions OIDC (story F02-S16). F09-S06 depends on it.
- The Week 4 task list puts the assistant deploy on Mon Dec 7. The Gateway (F08-S06) is not deployed yet, so live tests are expected to slip (see `adr/WDA-POC-Build-Blockers-and-Unblock-Plan.html`).
- Proposed new parameter, not yet in `config/parameters.md`: `bedrock_guardrail_id` (Guardrail ID and version per environment).
