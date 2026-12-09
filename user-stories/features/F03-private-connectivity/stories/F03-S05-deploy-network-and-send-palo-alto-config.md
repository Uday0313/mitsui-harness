---
id: F03-S05
feature: F3
title: Deploy the network to the POC account and send the Palo Alto configuration
tier: integrate
executor: mixed
owner: Venkat
repo: project-mep-AWS-Infrastructure
status: blocked
sow: D2
due: 2026-11-19
blocked_by: [DEP-07, DEP-05]
depends_on_stories: [F03-S01, F03-S02, F03-S03, F03-S04]
params: [vpc_cidr, onprem_cidrs, sql_server_cidrs, palo_alto_public_ip, palo_alto_routing_type, vpn_ike_version, vpn_ipsec_encryption, vpn_ipsec_integrity, vpn_dh_group, vpn_phase1_lifetime_s, vpn_phase2_lifetime_s]
human_gates: [CapNexus confirms the InfoSec VPN conditions by email to Matt Schiefelbein before traffic opens, Matt Schiefelbein applies the configuration]
---

## Story

As Venkat (DevOps), I want the VPC, VPN and endpoints deployed with Mitsui's real values, once, by hand from a reviewed and merged Infrastructure commit, so that Matt can configure the Palo Alto and bring the tunnels up.

## Context

Task list Thu Nov 19 (Solution Architect creates the AWS side and sends the config file). Mitsui configures its side by Fri Nov 20. The first deployment is a one-time manual exception approved by Soma (see Decisions). F02-S09 remains the ongoing pipeline deployment path. InfoSec approved the VPN on 2026-12-03 (DEP-05 resolved, InfoSec Q3 and Q4, RAID D-17) with three conditions: the firewall rule allows only the AWS DMS subnet to TCP 1433 on 172.18.1.245; tunnel logs are kept for the POC; the VPN is disabled at POC end unless Mitsui keeps it.

## Decisions (2026-12-02)

1. **One-time manual deployment.** On December 2, Soma approved it in Teams: "yes, one time manual deployment and testing before running as part of pipeline should be good." Venkat runs `cdk diff` and then `cdk deploy` by hand from the reviewed, merged Infrastructure commit. F02-S09 remains the ongoing pipeline deployment path.
2. **Config values.** At Infrastructure commit 8124d1a, `lib/config/poc.config.json` still contains placeholders. The real deployment values need a reviewed and merged Infrastructure PR. The scope of that PR is awaiting Soma's confirmation.
3. **Evidence Venkat collects.** The merged Infrastructure commit, POC account and region, the baseline KMS prerequisite check, the manual diff and deploy results, and the VPN resource IDs. Matt receives the Palo Alto configuration through his restricted OneDrive folder. The configuration file and pre-shared keys stay out of Git, evidence, chat, email and logs.
4. **Spend-limit SCPs.** On December 2, Soma confirmed by email that four spend-limit SCPs are attached through the project spend limit: BudgetsSpendLimitDenyBedrockUsage, BudgetsSpendLimitDenyLambdaUsage, BudgetsSpendLimitDenyNewWorkloads and BudgetsSpendLimitDenySageMakerUsage. They may block deployment or testing. Before deployment, confirm with Mitsui whether they block the planned work. The proposed $2,000 spend limit is for Mitsui to confirm and manage.
5. **Budget alerts.** Noah approved $1,000 per month for budget email alerts. Whether that value goes into the Infrastructure config PR is part of the scope question for Soma.

## Decisions (2026-12-04)

1. **Narrow DMS SQL egress to the SQL Server host.** Soma Muniyappa confirmed the decision in a direct Teams chat on 2026-12-04 at 12:09 PM (as displayed). His words: "yes narrow DMS SG egress" and "keep in mind not to shrink onprem-cidr." The DMS security group therefore allows outbound TCP 1433 only to `172.18.1.245/32`, not to the whole routed range `172.18.0.0/22`, and `onprem_cidrs` is not shrunk. The VPN still routes `172.18.0.0/22` (`onprem_cidrs`). The new parameter `sql_server_cidrs` carries the egress destination, and config validation requires each entry to lie entirely inside one `onprem_cidrs` entry. F03-S02 criterion 4 is amended to match. The 443 rules to the endpoint subnets are unchanged. This is consistent with the InfoSec Q3 condition above (firewall rule limited to the DMS subnet and TCP 1433 on 172.18.1.245).
2. **Deployment hold stays.** The Poc-Kms and Poc-Network deployments remain on hold (since 2026-12-03). Nothing is deployed by this decision. The 2026-12-03 pre-deployment diff predates the change, so Venkat repeats the `cdk diff` from the merged commit before any deploy.
3. **Implementation status.** Infrastructure PR #15 merged into `main` at `fac5846`. Offline validation passed before the final plan wording edit, including 61 Jest suites, 837 tests, and local `cdk synth`. The POC `cdk diff` from the merged commit is pending. Deployment remains on hold.

## Acceptance criteria

1. Given the real network values in a reviewed and merged Infrastructure commit, when Venkat runs `cdk deploy` by hand against the POC account (after a reviewed `cdk diff`), then the network, VPN and endpoint stacks deploy, and a second `cdk diff` shows no changes.
   - verify: `cdk diff` against the POC account shows no difference after the deployment.
2. Given the deployed VPN connection, when the Palo Alto configuration is generated for Mitsui's model and PAN-OS version, then it is sent to Matt through his restricted OneDrive folder.
   - verify: `npm run palo-alto-config` exits 0 and writes the file to a location outside the repository.
   - gate: Matt confirms receipt. The configuration file and pre-shared keys are not stored in Git, evidence, chat, email or logs.
3. Given InfoSec and change control, when traffic is about to open, then the InfoSec approval and any CAB ticket are recorded.
   - gate: InfoSec approval recorded in `user-stories/evidence/infosec/approval-2026-12-03.md` (RAID D-17). Before traffic opens, CapNexus confirms by email to Matt Schiefelbein how the Q3 conditions are met (InfoSec Q2), and the email is saved in `evidence/F03/deploy/`. Mike records the CAB ticket (DEP-04) in the RAID log, if needed.
4. Given Mitsui's required IKE/IPsec settings (InfoSec Q4), when the deployed tunnel options are read, then both tunnels offer only IKEv2, AES256-GCM-16, SHA2-384 and DH group 20, with phase 1 lifetime 28800 s and phase 2 lifetime 3600 s.
   - verify: `aws ec2 describe-vpn-connections` output saved in `evidence/F03/deploy/` shows only these values. This story makes the change in `project-mep-AWS-Infrastructure` before the deployment: `TUNNEL_ENCRYPTION` becomes `['AES256-GCM-16']`, `TUNNEL_INTEGRITY` becomes `['SHA2-384']` and `TUNNEL_DH_GROUPS` becomes `[20]` in `lib/network/vpn-config.ts`, with the F03-S03 unit tests updated first (tests first).
   - verify: `npm test` passes, and the synthesized VPN connection in `cdk synth` output lists only these values for both tunnels.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-07 | A+D | Real network values and Mitsui's device configuration | None. Real values needed. |
| DEP-05 | C | InfoSec has reviewed the architecture. Resolved 2026-12-03 (Q3, Q4) | None. |

## Evidence

In `evidence/F03/deploy/`: the merged Infrastructure commit, POC account and region, the baseline KMS prerequisite check, the manual `cdk diff` and `cdk deploy` results, the second `cdk diff` showing no changes, and the VPN resource IDs. The config file and pre-shared keys are not stored.

## Status log

- 2026-11-19: created
- 2026-12-02: Soma approved a one-time manual deployment and testing before the pipeline path is used. F02-S09 was removed from depends_on_stories because the manual deployment does not need the pipeline; F02-S09 remains the ongoing deployment path. Story stays blocked on DEP-07 and DEP-05.
- 2026-12-03: Infrastructure PR #13 merged at `d3fdae8`. Venkat ran the pre-deployment diff for Poc-Kms and Poc-Network. Soma put both deployments on hold to avoid idle charges while Mitsui confirms its readiness.
- 2026-12-03: InfoSec approved the VPN (DEP-05 resolved, Q3 and Q4; Matt Schiefelbein and Noah Jackson, RAID D-17). Criterion 3 updated to the approval and the condition email; criterion 4 added for Mitsui's single IKE/IPsec values, which need an Infrastructure change to `vpn-config.ts`. Story stays blocked on DEP-07.
- 2026-12-04: Soma's decision recorded (direct Teams chat, 12:09 PM): DMS SQL egress narrowed to `172.18.1.245/32` on TCP 1433 (`sql_server_cidrs`), VPN routing unchanged at `172.18.0.0/22`. Poc-Kms and Poc-Network deployments remain on hold.
- 2026-12-09: The solution architect reported that Mitsui had approved the POC infrastructure deployment and directed DevOps to deploy and test the VPN. This lifts the December 3 deployment hold. Deployment and VPN test results are pending.
