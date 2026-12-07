---
id: F12
title: Audit trail and monitoring
sow: D8
due: 2026-12-09
status: draft
depends_on_features: [F2, F8, F9]
blocked_by: [DEP-24, DEP-27]
---

## Description

Every question is traceable to a named user, tool call, SQL statement, time and result size using AgentCore Observability, CloudTrail and Bedrock invocation logging. Logs are encrypted with the customer-managed KMS key. A CloudWatch dashboard shows latency, errors and throttling. Alarms (partial load, errors) go by SNS email to the Mitsui distribution list.

Approved 2026-12-03 (InfoSec Q9): logging of questions, tool calls, SQL, result sizes and full Bedrock prompts and responses. Log readers and alarm recipients: AWSMEP-Management@mitsui-ep.com (`alarm_distribution_list`). Log access goes through a named Entra group, and log-bucket access is logged by CloudTrail.

The scope call (`knowledge/project-scope-11232026.md`) asks to show evaluation and observability: traces of how the assistant decides, and the CloudWatch GenAI observability dashboard.

Source: `WDA-POC-Feature-List.md`, F12. `user-stories/evidence/infosec/approval-2026-12-03.md`, Q9.

## Feature-level acceptance criteria

| # | Criterion | Covered by |
|---|---|---|
| 1 | For 20 sampled pilot questions, an audit record shows user, question, tool calls, SQL, timestamp and row count, with no gaps. | F12-S01, F12-S06 |
| 2 | Records are tied to a named person even if the identity-propagation fallback is in use. | F12-S01, F12-S06 |
| 3 | CloudTrail captures Athena, Lake Formation and DMS API activity and is stored in the Log Archive account. | F12-S05 |
| 4 | Logs and the Bedrock invocation log are encrypted with the customer-managed KMS key, and only the people InfoSec named can read them. | F12-S02 |
| 5 | The dashboard shows latency, errors and throttling, and the latency report supports the 60-second claim. | F12-S03 |
| 6 | A test alarm reaches every recipient on the Mitsui distribution list. | F12-S04 |
| 7 | Retention: Bedrock invocation logs are kept until 90 days after POC end; CloudTrail, AgentCore Observability and DMS logs for the POC plus 1 year. This is recorded in the runbook. | F12-S02 (runbook entry in F14-S01) |

## Stories

| ID | Title | Tier | Executor | Blocked by | Status |
|---|---|---|---|---|---|
| [F12-S01](stories/F12-S01-audit-record-per-question.md) | Write one audit record per question that names the user in both identity modes | build | agent | none | ready |
| [F12-S02](stories/F12-S02-encrypted-logging-and-retention.md) | Turn on Bedrock invocation logging and AgentCore Observability with KMS, retention and restricted readers | build | agent | none | ready |
| [F12-S03](stories/F12-S03-dashboard-and-genai-traces.md) | Build the latency, error and throttling dashboard with GenAI observability traces | build | agent | none | ready |
| [F12-S04](stories/F12-S04-alarm-routing-and-test-alarm.md) | Route alarms to the Mitsui distribution list and send a test alarm | integrate | mixed | DEP-24 | blocked |
| [F12-S05](stories/F12-S05-cloudtrail-coverage-check.md) | Verify CloudTrail captures Athena, Lake Formation and DMS in Log Archive | integrate | mixed | DEP-02 | blocked |
| [F12-S06](stories/F12-S06-sample-audit-trace.md) | Trace 20 sampled pilot questions end to end | integrate | mixed | DEP-22, DEP-24 | blocked |

## Open points

- Criterion 7 updated 2026-12-05 per InfoSec Q9. The feature list said "Retention uses AWS defaults". Values: `log_retention_bedrock_invocation` and `log_retention_audit` in `config/parameters.md`.
- DEP-24: InfoSec gave a mail address (AWSMEP-Management@mitsui-ep.com) for log readers. The Entra group name behind it is still open. `log_reader_principals` stays a placeholder until Matt Schiefelbein names it.
- DEP-27 (type E): decided 2026-12-05, `identity_mode` defaults to `group_fallback`, with `propagated` behind the switch. In `group_fallback` the user's identity comes from the token at the tool and assistant layer, not from Athena. F12-S01 must name the user in both modes.
- The organization trail is run by Mitsui's Control Tower. F12-S05 verifies it; it does not create a trail.
- F12-S04 reuses the SNS topic built in F04-S07. It does not create a second topic.
- Latency report (criterion 5) also feeds F10 criterion 5 and F13-S07.
