---
id: F14-S06
feature: F14
title: Run knowledge transfer, submit D10 and D11, remove CapNexus access
tier: integrate
executor: mixed
owner: Mike
repo: planning
status: blocked
sow: D10, D11
due: 2026-12-24
blocked_by: [DEP-23, DEP-28]
depends_on_stories: [F14-S01, F14-S03, F14-S05]
params: []   # proposed: it_operations_owner, post_poc_decision
human_gates: [Mitsui IT operations owner attends the KT session, Noah Jackson receives D10 and D11 with acceptance forms, Mitsui confirms CapNexus access is removed]
---

## Story

As Mike (engagement manager), I want the knowledge-transfer session held, D10 and D11 submitted with acceptance forms, and CapNexus access removed, so that the POC is formally handed over and the review clock runs.

## Context

Task list Week 6, Thu Dec 24. The review period is 8 business days and ends by Fri Jan 8, 2027. InfoSec Q12: keep or pause removes CapNexus access at handover; tear-down removes it after the F14-S02 run and teardown report. Access to remove: CapNexusDeploymentRole, Identity Center assignments for CapNexus engineers, Entra guest accounts, MEPUSA.ghe.com repository access.

## Acceptance criteria

1. Given the runbook, when the KT session is held with the named IT operations owner, then attendance and the date are recorded on or before Dec 24.
   - gate: Mitsui IT operations owner attends (DEP-28).
2. Given D10 and D11, when submitted, then Noah Jackson receives each with an acceptance form and the review clock end date (by 2027-01-08) is recorded.
   - gate: Mike records the submission and clock dates in the RAID log.
3. Given the access list, when access is removed, then every CapNexus role, assignment, guest account and repository permission is listed with its removal date.
   - verify: `user-stories/evidence/F14/access-removal.md` has a removal date on every row.
   - gate: Mitsui confirms removal in writing.
4. Given a tear-down decision, when the F14-S02 run completes, then the teardown report is sent to Matt Schiefelbein within 30 days of the decision.
   - gate: Matt Schiefelbein receives the report (InfoSec Q12).

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-28 | A+C | IT operations owner, attendees, post-POC decision | none |
| DEP-23 | C | Acceptance owner for D10 and D11 | Noah Jackson (confirmed 2026-11-20) |

## Evidence

`user-stories/evidence/F14/handover/` (KT attendance, submissions, access-removal record, teardown report if applicable).

## Status log

- 2026-12-05: created
