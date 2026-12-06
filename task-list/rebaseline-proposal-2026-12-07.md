# Re-baseline proposal: Weeks 4 to 6 (for the Mon Dec 7 status call)

Status: **proposal**, written 2026-12-05 by the Solution Architect. Not agreed with Mitsui. The week files (`week-4/` to `week-6/`) and `WDA-POC-Task-List.xlsx` stay unchanged until Noah Jackson agrees a plan in writing (SOW Assumption 8, F01-S06).

Sources: `adr/WDA-POC-Build-Blockers-and-Unblock-Plan.html`, `user-stories/dependencies/README.md`, `user-stories/raid-log.md`, story front-matter for F1 to F14.

## 1. Why the current dates cannot hold

On Dec 5 nothing is deployed to the POC account 166390307071. The first load was planned for Nov 25 and has not run. The Week 4 plan needs the Gateway live, a Bedrock quota above 0 and the daily load stable by Fri Dec 11. All three wait on Mitsui items that are still open (critical path 1 to 6 in the blocker plan).

Story due dates stay as the task list set them. This file proposes the dates the plan can actually reach, and the trigger that moves them again.

## 2. Assumptions: what must close, and by when

Plan A (below) holds only if these close by the dates shown. Each is a row in the blocker plan.

| Item | Owner | Close by |
|---|---|---|
| Protected `poc` environment in both repositories (DEP-25) | Mitsui GHE admin | Tue Dec 8 |
| Spend limit 2,000 USD confirmed (DEP-26) | Noah Jackson | Tue Dec 8 |
| POC account confirmed, landing zone export (DEP-02) | Noah Jackson | Tue Dec 8 |
| VPN change request, static IP, DNS, Palo Alto config applied (DEP-07, DEP-04) | Matt Schiefelbein | Wed Dec 9 |
| Approved table list signed, A1/A3/A4 returned, read-only logins created (DEP-10, DEP-08, DEP-09) | Noah Jackson, DBAs | Wed Dec 9 |
| Load window agreed (DEP-12); SDEDBPROD approach or default (DEP-11) | Noah Jackson | Wed Dec 9 |
| Entra session: groups, three apps, tenant values, users A/B/C (DEP-14, D-04) | Matt Schiefelbein | Wed Dec 9 |
| Bedrock Opus 5.5 and Sonnet 5.5 quotas restored (I-17) | Noah Jackson, AWS account team | Wed Dec 9 |
| Azure subscription named, Teams channel approved (DEP-18, DEP-19) | Noah Jackson | Thu Dec 10 |
| Question set frozen, descriptions received (DEP-21, DEP-17) | Noah Jackson, SMEs | Thu Dec 10 |

CapNexus items, already decided on Dec 5: identity mode `group_fallback` (RAID D-18), Code repository delivery by GitHub Actions OIDC (RAID D-19, story F02-S16).

## 3. Plan A (recommended): keep the Dec 24 readout, start the unattended window Tue Dec 15

The daily load runs every day, weekends included. A first load on Thu Dec 10 gives five consecutive runs by Mon Dec 14. The two-week window can then run Tue Dec 15 to Mon Dec 28.

| Milestone | Current plan | Plan A | Stories |
|---|---|---|---|
| Baseline deployed to POC | Nov 20 | Tue Dec 8 | F02-S09 |
| Code repository deploys | Nov 23 | Wed Dec 9 | F02-S16 |
| VPN up, TCP to SQL Servers | Mon Nov 23 | Wed Dec 9 | F03-S05, F03-S06, F03-S07 |
| First loads | Wed Nov 25 | Thu Dec 10 | F04-S01, F04-S09, F04-S10 |
| Entra federation and token issuer | Dec 1 | Thu Dec 10 | F06-S01 to S03, F06-S05 |
| Lake Formation matrix and first A/B/C test | Fri Dec 4 | Fri Dec 11 | F07-S03, F07-S04, F07-S06 |
| Gateway live in POC | Thu Dec 3 | Fri Dec 11 | F08-S05, F08-S06 |
| Four clean loads | Fri Dec 4 | Sun Dec 13 | F04-S11 |
| Stable load (five clean) | Fri Dec 11 | Mon Dec 14 | F04-S12 |
| Assistant live in POC | Mon Dec 7 | Mon Dec 14 | F09-S06 |
| Audit, dashboard, alarms live | Dec 7 to 9 | Mon Dec 14 | F12-S01 to S04 |
| Unattended window and load freeze | Dec 14 to Dec 25 | **Tue Dec 15 to Mon Dec 28** | F04-S13 |
| Teams bot in pilot channel | Tue Dec 8 | Tue Dec 15 | F10-S03, F10-S04 |
| Pilot opens | Mon Dec 14 | Tue Dec 15 | F10-S05, F13-S06 |
| Claude Code and Desktop working | Wed Dec 9 | Wed Dec 16 | F11-S03, F11-S04 |
| Question-set evaluation and tuning | Dec 14 to 16 | Wed Dec 16 to Fri Dec 18 | F13-S02, F13-S03 |
| Security, permission and latency tests | Dec 14 to 16 | Thu Dec 17 to Fri Dec 18 | F13-S04, F13-S05, F13-S07 |
| Runbook, teardown report process, cost estimate | Thu Dec 17 | Fri Dec 18 | F14-S01, F14-S02, F14-S04 |
| Code freeze, evidence pack (except load) | Fri Dec 18 | **Mon Dec 21** | F13-S01, F13-S08 |
| Mitsui testing | Dec 21 to 24 | Dec 21 to 24 (no change) | F13-S09 |
| Readout and handover | Thu Dec 24 | Thu Dec 24 (no change) | F14-S05, F14-S06 |
| Load evidence export | Thu Dec 24 (Dec 14 to 24) | Thu Dec 24 (Dec 15 to 23), addendum Tue Dec 29 (Dec 24 to 28) | F04-S13 |

What Plan A costs:

- Only two business days between the stable load and the window start. Any load fix after Dec 15 breaks the freeze.
- Pilot users get about 7 business days instead of 9 to ask five questions each.
- The load evidence addendum (Dec 24 to Dec 28) arrives after the readout. Mitsui DBAs check the holiday loads on Tue Dec 29.
- Code freeze moves from Fri Dec 18 to Mon Dec 21, so Week 6 testing starts the same day.

## 4. Plan B: trigger and effect

**Trigger:** any row in section 2 still open on **Thu Dec 10**.

**Effect:** every date in Plan A moves day for day by the slip. The readout moves past Dec 24 into January 2027, past the Period of Performance end (about Dec 23, RAID R-01). That needs Change Control or written agreement from Noah Jackson. Log the slip with date and cause under F01-S06 on the day it happens.

## 5. What Mitsui must agree on Dec 7

1. Plan A dates, and the Dec 10 trigger for Plan B.
2. Unattended window Tue Dec 15 to Mon Dec 28, with no source, VPN or SQL Server change in that period (DEP-04, DEP-12).
3. Load evidence: export on Dec 24 plus an addendum checked by the DBAs on Tue Dec 29 (RAID D-03).
4. Pilot opens Tue Dec 15 (RAID I-03; the SOW says Week 6).
5. Readout on Dec 24 reports the load result as interim, final after the Dec 29 addendum.
6. Who on the Mitsui side approves deploys and raises the spend limit between Dec 15 and Dec 28.
7. The Dec 10 "Mitsui test environment" in the Week 4 plan means the POC account 166390307071.

## 6. Task-list corrections to make once a plan is agreed

- Week 3, Wed Dec 2: `run_select_query` should read `run_select` (RAID I-02, F08-S01).
- Week 4, Thu Dec 10: define the test environment as the POC account (or name the other environment).
- Week 4 to Week 6: add the story ID to each task. Stories now exist for F9 to F14, F01-S07 and F02-S16.
- Week 3, Thu Dec 3: the Azure Bot creation moves to F10-S03 under Plan A (Thu Dec 10 to Tue Dec 15).
- Update `README.md` here and `WDA-POC-Task-List.xlsx` to the agreed dates.

## 7. Build work that runs regardless of Mitsui items

These stories need no Mitsui input and continue now, so deploys can follow as soon as the blockers close:

- F4: F04-S07 alarms, F04-S08 orchestration.
- F5: F05-S03 catalog loader, F05-S04 schema-change detection.
- F6: F06-S04 token issuer construct, F06-S06 identity spike, F06-S09 workgroup.
- F7: F07-S01, S02, S05, S07.
- F8: F08-S01 to S04.
- F9 to F14: every story with tier `build` and status `ready` (assistant, bot endpoint, client rules, audit and dashboards, evaluation harness, acceptance-matrix skeleton, runbook draft, teardown extension, cost report).
