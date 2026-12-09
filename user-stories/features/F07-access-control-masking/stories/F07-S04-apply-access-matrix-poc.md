---
id: F07-S04
feature: F7
title: Apply the access matrix in the POC account
tier: integrate
executor: mixed
owner: Venkat
repo: project-mep-AWS-Code
status: blocked
sow: D4
due: 2026-12-04
blocked_by: [DEP-14, DEP-16]
depends_on_stories: [F07-S01, F07-S02, F06-S03]
params: [access_matrix_file, masked_column, entra_groups, identity_mode, tool_lambda_role_name]   # access_matrix_file, identity_mode and tool_lambda_role_name are proposed
human_gates: [Venkat approves the pipeline deployment to the POC account, Matt Schiefelbein approves the wda-grp-* trust policies by email]
---

## Story

As Venkat (DevOps), I want the Lake Formation grants and masking filter deployed to the POC account, first from the proposed matrix and then from the signed one, so that the Week 3 permission tests run against real tables and real Entra groups.

## Context

Task list Week 3, Wed Dec 2: configure Lake Formation by Entra group and the masked column. The matrix is signed on Fri Dec 4 (F07-S03), so deploy the proposed matrix on Dec 2 and re-deploy the signed one on Dec 4. Needs the approved tables loaded in S3 Tables (F4) and the Entra groups in Identity Center (F06-S03).

`identity_mode` is `group_fallback` (build default decided 2026-12-05, RAID D-18), so the deployment includes the `wda-grp-<group>` roles built by F07-S01 and the grants target them. `propagated` stays behind the switch.

Before the first POC deployment, Matt Schiefelbein (InfoSec) approves the `wda-grp-*` trust policies by email (account principal with an `ArnEquals` condition on `aws:PrincipalArn`, so only the tool Lambda execution role may assume them; see F07-S01).

## Acceptance criteria

1. Given the proposed matrix, when the pipeline deploys on Dec 2, then the grants and the data filter exist for every table in the matrix.
   - verify: `scripts/check-lf-deployed.sh --env poc` compares `aws lakeformation list-permissions` with the matrix and exits 0. Script created by this story.
2. Given the signed matrix (F07-S03), when the pipeline re-deploys, then the deployed grants match the signed matrix and no extra grants exist.
   - verify: the same script exits 0 after the re-deploy.
3. Given the deployment, when the permission export is saved, then it is in the evidence folder for InfoSec.
   - verify: `user-stories/evidence/F07/lf-permissions-<date>.json` exists.
   - gate: Venkat approves the pipeline run.
4. Given the deployment, when the `wda-grp-*` roles are inspected in the POC account, then one exists for each data-access group in the matrix, each trust policy lets only the tool Lambda execution role assume it, and any other principal is refused.
   - verify: `scripts/check-lf-deployed.sh --env poc` also reads each `wda-grp-*` role with `aws iam get-role` and checks that the set matches the matrix and that each trust policy has exactly one statement: `Allow`, `sts:AssumeRole` only, principal the POC account root only, and one `ArnEquals` condition on `aws:PrincipalArn` equal to `arn:aws:iam::<poc account>:role/<tool_lambda_role_name>`. It then runs `aws sts assume-role` on each role as the principal running the script (not the tool role) and expects `AccessDenied`. It exits 0 only if all checks pass. The trust policies are saved to `user-stories/evidence/F07/wda-grp-trust-<date>.json`.
   - gate: Matt Schiefelbein's email approval of the trust policies is filed in `user-stories/evidence/F07/` before the first POC deployment.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-14 | D+B+A | Entra groups synced to Identity Center | none |
| DEP-16 | A+C | Signed matrix | Proposed matrix on Dec 2 |
| DEP-27 | E | Identity mode | `group_fallback` (decided 2026-12-05), `propagated` behind the switch |

## Evidence

Lake Formation permission exports for Dec 2 and Dec 4. `wda-grp-*` trust policy export and InfoSec approval email.

## Status log

- 2026-11-19: created
- 2026-12-03: InfoSec Q6: all data is Internal with no sensitive columns. The masked column is a demonstration column proposed by CapNexus and approved by Matt Schiefelbein by email (F07-S03). Build continues against the placeholder.
- 2026-12-09: DEP-27 placeholder updated to `group_fallback` (RAID D-18). Added criterion 4: deploy and check the `wda-grp-*` roles created by F07-S01, with an InfoSec gate on their trust policies.
