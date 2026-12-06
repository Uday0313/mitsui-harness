---
id: F14
title: Readout, handover and runbook
sow: D10, D11
due: 2026-12-24
status: draft
depends_on_features: [F2, F12, F13]
blocked_by: [DEP-23, DEP-25, DEP-28]
---

## Description

Hand over code, IaC, configuration and a runbook to the Mitsui IT operations owner, run a knowledge-transfer session, and hold the readout with an actual-usage AWS run-cost estimate and next-phase recommendation (D10, D11). Mitsui decides to keep, pause or tear down the resources.

Source: `WDA-POC-Feature-List.md`, F14. InfoSec approval 2026-12-03, Q12 (`user-stories/evidence/infosec/approval-2026-12-03.md`). Task list Week 5, Thu Dec 17 and Week 6, Thu Dec 24.

## Feature-level acceptance criteria

| # | Criterion | Covered by |
|---|---|---|
| 1 | The runbook covers: daily load and alarms, rerun procedure, secret rotation, SCIM token renewal, Region/limits settings, and teardown. | F14-S01 |
| 2 | The IaC and pipeline repository is in the agreed home, and a Mitsui engineer can deploy from it. | F14-S03 |
| 3 | The knowledge-transfer session is held with the named IT operations owner by Thu Dec 24. | F14-S06 |
| 4 | The readout deck states results against each criterion, an AWS run-cost estimate from actual usage, and the next-phase recommendation (for example Quorum, QLS/LIS, Oracle, geospatial). | F14-S04, F14-S05 |
| 5 | Noah Jackson records the keep, pause or tear down decision. | F14-S05 |
| 6 | CapNexus access is removed after handover. | F14-S06 |
| 7 | D10 and D11 are submitted with acceptance forms, and the 8-business-day review period is recorded (ends by Fri Jan 8, 2027). | F14-S06 |
| 8 | New, from InfoSec Q12 (2026-12-03): on tear-down, copied data, staging files and secrets are deleted within 30 days and a teardown report lists each resource deleted or disabled with its date. The VPN (Q3), the read-only SQL login (Q5) and the bot endpoint (Q10) are disabled unless Mitsui keeps them. Keep or pause removes CapNexus access at handover. | F14-S02, F14-S06 |

## Stories

| ID | Title | Tier | Executor | Blocked by | Status |
|---|---|---|---|---|---|
| [F14-S01](stories/F14-S01-runbook.md) | Write the runbook (Deliverable 11) | build | mixed | none | ready |
| [F14-S02](stories/F14-S02-teardown-report-and-30-day-deletion.md) | Extend teardown to the InfoSec Q12 deletion and teardown report | build | agent | none | ready |
| [F14-S03](stories/F14-S03-mitsui-deploy-test-and-repository-handover.md) | Prove a Mitsui engineer can deploy and hand over repository access | integrate | mixed | DEP-25, DEP-28 | blocked |
| [F14-S04](stories/F14-S04-actual-usage-run-cost.md) | Produce the run-cost estimate from actual usage | build | agent | none | ready |
| [F14-S05](stories/F14-S05-readout-deck-and-decision.md) | Prepare and hold the readout (Deliverable 10) | integrate | mixed | DEP-28 | blocked |
| [F14-S06](stories/F14-S06-knowledge-transfer-submission-and-access-removal.md) | Run knowledge transfer, submit D10 and D11, remove CapNexus access | integrate | mixed | DEP-23, DEP-28 | blocked |

## Open points

- DEP-25: both repositories stay on MEPUSA.ghe.com (Noah Jackson, 2026-11-30). Criterion 2 is therefore met by a Mitsui engineer deploying from those repositories, not by moving them. The task list line "Move the repository to Mitsui if agreed" (Week 5, Thu Dec 17) should be read that way.
- Criterion 8 is new and comes from InfoSec Q12. The feature list F14 criteria should be updated to include it.
- The keep, pause or tear-down decision is made at the readout on Dec 24, but the 30-day deletion clock (Q12) only starts if Mitsui chooses tear-down. F14-S02 builds and dry-runs the teardown; the real run happens after the decision and may fall after the review period.
- Retention for the runbook comes from InfoSec Q9 (Bedrock invocation logs until 90 days after POC end; CloudTrail, AgentCore Observability and DMS logs for the POC plus 1 year), not AWS defaults.
- Proposed new parameters, not yet in `config/parameters.md`: `it_operations_owner` (named Mitsui IT operations owner, DEP-28), `readout_attendees` (DEP-28), `post_poc_decision` (keep, pause or tear down, DEP-28).
