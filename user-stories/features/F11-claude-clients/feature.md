---
id: F11
title: IT/PMO access from Claude Code and Claude Desktop
sow: D7
due: 2026-12-09
status: draft
depends_on_features: [F6, F8]
blocked_by: [DEP-14, DEP-15, DEP-20]
---

## Description

IT/PMO users add the Gateway as an MCP server in Claude Code and Claude Desktop. They sign in with their own Entra account through the pre-registered WDA-Clients app (Entra has no dynamic client registration). They can list, describe, sample and SELECT. If Claude Desktop calls from Anthropic's cloud, the Gateway is internet-reachable and protected only by the JWT authorizer, which InfoSec must approve.

Approved 2026-12-03 (InfoSec Q11): Claude Code for `sg-wda-itpmo-tools` members on Mitsui-managed laptops, configured to use Claude on Bedrock. Claude Desktop for named users on the Mitsui Claude Team plan, with the Gateway as a custom connector; Development Partner Program off; no personal Claude accounts. The Gateway accepts only WDA-API tokens for `sg-wda-itpmo-tools` members, with WAF and a per-user rate limit. WDA-Clients tokens last 1 hour or less, and MFA is required.

Source: `WDA-POC-Feature-List.md`, F11. `user-stories/evidence/infosec/approval-2026-12-03.md`, Q11.

## Feature-level acceptance criteria

| # | Criterion | Covered by |
|---|---|---|
| 1 | InfoSec approves the connection method in writing, including acceptance that returned rows reach the Claude client and its model provider. | Met 2026-12-03 by InfoSec Q11 (`user-stories/evidence/infosec/approval-2026-12-03.md`). F11-S04 checks the evidence is in the pack. |
| 2 | On a Mitsui-managed laptop, a member of `sg-wda-itpmo-tools` signs in through Entra (MFA applies) from Claude Code and from Claude Desktop. | F11-S02, F11-S03 |
| 3 | From each client, a recorded session shows list, describe, sample and SELECT working. | F11-S04 |
| 4 | A user outside `sg-wda-itpmo-tools` cannot use the tools. | F11-S01, F11-S04 |
| 5 | Users A, B and C get the same permission results as in Teams. | F11-S04 (reuses the F07-S05 test harness) |
| 6 | A write attempt from each client is refused. | F11-S04 |
| 7 | The IT/PMO lead signs off on the recorded sessions. | F11-S04 |

## Stories

| ID | Title | Tier | Executor | Blocked by | Status |
|---|---|---|---|---|---|
| [F11-S01](stories/F11-S01-client-entry-point-rules.md) | Restrict the client entry point to IT/PMO tokens with short lifetime and a per-user rate limit | build | agent | none | ready |
| [F11-S02](stories/F11-S02-client-setup-guides.md) | Write the Claude Code and Claude Desktop setup guides | build | agent | none | ready |
| [F11-S03](stories/F11-S03-managed-laptop-sign-in-test.md) | Test sign-in from a Mitsui-managed laptop and resolve Conditional Access issues | integrate | mixed | DEP-14, DEP-15, DEP-20 | blocked |
| [F11-S04](stories/F11-S04-recorded-sessions-and-signoff.md) | Record client sessions, run permission and write tests, get IT/PMO sign-off | integrate | mixed | DEP-14, DEP-20 | blocked |

## Open points

- F08-S03 status log (2026-12-03): the Teams path (assistant runtime) also calls the Gateway. The `sg-wda-itpmo-tools` rule must apply to the client entry point only, or the Teams groups need adding. Soma confirms with Matt Schiefelbein before F11-S01 is built. F11-S01 builds the rule behind a separate client entry point (proposed) so the Teams path is not affected.
- F08-S03 and F08-S06 own the Gateway, its JWT authorizer, WAF and the POC deployment. F11-S01 adds only the client entry-point rules on top.
- DEP-20: only Noah Jackson is named as a Claude Desktop user (`claude_desktop_users`). The full list is still open.
- DEP-15: Conditional Access can block loopback or device-code sign-in. The policy list from Matt Schiefelbein is still open (F06-S08).
- Who on the Mitsui Claude Team plan adds the Gateway as a custom connector is not recorded. F11-S03 asks Noah Jackson.
- Proposed new parameter, not yet in `config/parameters.md`: `client_rate_limit_per_user` (requests per minute per user at the client entry point).
