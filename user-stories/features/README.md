# Feature map

Build order from the feature list: F1, F2, F3, F4, F5 and F6 (parallel), F7, F8, F9, then F10, F11 and F12 (parallel), then F13 and F14.

| ID | Feature | SOW | Due | Stories written | Folder |
|---|---|---|---|---|---|
| F1 | Mobilization, plan and governance | D1 | Nov 20 | 7 | [F01-mobilization-governance](F01-mobilization-governance/feature.md) |
| F2 | AWS landing zone and POC account as code | D2 | Nov 19 to 20 | 16 | [F02-landing-zone-as-code](F02-landing-zone-as-code/feature.md) |
| F3 | Private connectivity (VPN and PrivateLink) | D2 | Nov 23 | 8 (3 ready, 5 blocked) | [F03-private-connectivity](F03-private-connectivity/feature.md) |
| F4 | Daily one-way data copy into S3 Tables | D3 | Nov 25 to Dec 11 | 13 (9 ready, 4 blocked) | [F04-daily-data-copy](F04-daily-data-copy/feature.md) |
| F5 | Data catalog with SME descriptions | D3 | Dec 10 | 6 (5 ready, 1 blocked) | [F05-data-catalog](F05-data-catalog/feature.md) |
| F6 | Identity federation (Entra to AWS) | D4 | Dec 1 to 2 | 9 (3 ready, 6 blocked) | [F06-identity-federation](F06-identity-federation/feature.md) |
| F7 | Data access control and column masking | D4 | Dec 2 to 4 | 7 (4 ready, 3 blocked) | [F07-access-control-masking](F07-access-control-masking/feature.md) |
| F8 | MCP tool layer behind AgentCore Gateway and Policy | D5 | Dec 3 | 6 (4 ready, 2 blocked) | [F08-mcp-tool-layer](F08-mcp-tool-layer/feature.md) |
| F9 | Well Data Assistant on AgentCore Runtime | D6 | Dec 7 | 7 (5 ready, 2 blocked) | [F09-well-data-assistant](F09-well-data-assistant/feature.md) |
| F10 | Microsoft Teams channel bot | D6 | Dec 8 | 5 (2 ready, 3 blocked) | [F10-teams-bot](F10-teams-bot/feature.md) |
| F11 | IT/PMO access from Claude Code and Claude Desktop | D7 | Dec 9 | 4 (2 ready, 2 blocked) | [F11-claude-clients](F11-claude-clients/feature.md) |
| F12 | Audit trail and monitoring | D8 | Dec 7 to 9 | 6 (3 ready, 3 blocked) | [F12-audit-monitoring](F12-audit-monitoring/feature.md) |
| F13 | Evaluation, security tests and pilot | D9 | Dec 14 to 24 | 10 (10 blocked) | [F13-evaluation-pilot](F13-evaluation-pilot/feature.md) |
| F14 | Readout, handover and runbook | D10, D11 | Dec 24 | 6 (3 ready, 3 blocked) | [F14-readout-handover](F14-readout-handover/feature.md) |

Known schedule conflict: F7, F8 and F9 are due before F5 (Dec 10), and they need its descriptions. Each of those features' stories should use placeholder descriptions until F5 is complete.

Re-baseline: the dates above are the task-list due dates. `../../task-list/rebaseline-proposal-2026-12-07.md` proposes the dates the plan can reach (not agreed with Mitsui).
