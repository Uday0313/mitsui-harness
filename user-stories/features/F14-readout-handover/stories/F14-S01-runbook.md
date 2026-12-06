---
id: F14-S01
feature: F14
title: Write the runbook (Deliverable 11)
tier: build
executor: mixed
owner: Soma
repo: planning
status: ready
sow: D11
due: 2026-12-17
blocked_by: []
depends_on_stories: [F02-S05]
params: [load_window, alarm_distribution_list, log_retention_bedrock_invocation, log_retention_audit, limit_run_select_rows, timeout_run_select_s, timeout_question_s, aws_home_region, aws_allowed_regions]
human_gates: [Soma reviews the runbook, Mitsui IT operations owner receives it at handover]
---

## Story

As Soma (solution architect), I want a runbook that lets the Mitsui IT operations owner run, fix and tear down the POC without CapNexus, so that Deliverable 11 can be handed over.

## Context

Task list Week 5, Thu Dec 17. The draft can start now from the repositories, the parameters and the feature files; final values are filled as each feature is deployed. Values to record: SCIM token renewal date (one-year token, F06-S03), AgentCore Policy row limits and timeouts (F08-S04, InfoSec Q7), log retention per InfoSec Q9 (not AWS defaults), alarm recipients, load window, Region settings. Teardown follows InfoSec Q12 (F14-S02).

## Acceptance criteria

1. Given the runbook, when checked, then it has sections for daily load and alarms, rerun procedure, secret rotation, SCIM token renewal, Region and limits settings, and teardown.
   - verify: `scripts/check-runbook.sh` exits 0 (all six sections present and non-empty). Script created by this story.
2. Given `config/parameters.md`, when the runbook is built, then every limit, timeout, retention and Region value in it equals the parameter value, and no placeholder remains at handover.
   - verify: `scripts/check-runbook.sh --params` exits 0.
3. Given the SCIM token, when recorded, then the runbook states its issue date and renewal date.
   - verify: `scripts/check-runbook.sh` finds a dated SCIM renewal line.
4. Given the teardown section, when read, then it describes the Q12 deletion, the teardown report and disabling the VPN, SQL login and bot endpoint, and points to the F14-S02 script.
   - verify: `scripts/check-runbook.sh` finds the teardown script path.
5. Given the final draft, when reviewed, then Soma approves it for handover.
   - gate: Soma reviews by Dec 17.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-12 | A | Load window | `load_window` placeholder |
| DEP-24 | A | Alarm recipients and log readers | AWSMEP-Management@mitsui-ep.com (InfoSec Q9) |
| DEP-28 | A+C | IT operations owner to receive it | Addressed to "Mitsui IT operations owner" |

## Evidence

`user-stories/evidence/F14/runbook.md` (the delivered runbook) and the check output.

## Status log

- 2026-12-05: created
