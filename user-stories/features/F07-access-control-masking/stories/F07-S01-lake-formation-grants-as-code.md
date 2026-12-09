---
id: F07-S01
feature: F7
title: Build Lake Formation table grants by Entra group as code
tier: build
executor: agent
owner: Venkat
repo: project-mep-AWS-Code
status: ready
sow: D4
due: 2026-12-01
blocked_by: []
depends_on_stories: [F02-S12]
params: [entra_groups, approved_table_list, identity_mode, access_matrix_file, tool_lambda_role_name]   # identity_mode, access_matrix_file and tool_lambda_role_name are proposed
human_gates: []
---

## Story

As Venkat (DevOps), I want Lake Formation table grants generated from one access matrix file, so that changing who sees which table is a config change and the same code works in the sandbox and the POC account.

## Context

Workflow step D8. The grants read `access_matrix_file` (proposed: `config/access-matrix.yaml`, the machine form of Appendix E3). Until the matrix is signed (F07-S03), use a sandbox matrix with dummy tables in the three databases and the group names from `entra_groups`.

Two modes behind `identity_mode` (DEP-27):
- `propagated`: grant to the Identity Center groups.
- `group_fallback`: grant to one IAM role per Entra group (`wda-grp-<group>`).

This story also creates the `wda-grp-<group>` roles (decided 2026-12-09; no other story did). They hold the Lake Formation grants, so they live in the same CDK app and change with the matrix:
- One role per data-access group in the matrix: `sg-wda-users-well`, `sg-wda-users-geo`, `sg-wda-users-econ`, `sg-wda-econ-sensitive`, named by dropping the `sg-wda-` prefix (for example `wda-grp-users-well`). No role for `sg-wda-itpmo-tools`, `sg-wda-admins` or `sg-wda-capnexus-engineers`: they control client entry and administration, not table access.
- The trust policy allows `sts:AssumeRole` only from the tool Lambda execution role, named by `tool_lambda_role_name` (built by F08-S02). The principal is this AWS account (`arn:aws:iam::<account>:root`), and an `ArnEquals` condition on `aws:PrincipalArn` limits it to the exact role ARN `arn:aws:iam::<account>:role/<tool_lambda_role_name>` (no wildcard). IAM checks that a role named directly as a principal exists, so naming the Lambda role there would force F08-S02 to deploy first, and a recreated Lambda role would break the trust. With the account principal and the condition, the two stacks can deploy in either order. No Identity Center permission set, user or other principal may assume these roles.
- The roles carry only the IAM permissions Athena and Lake Formation need to run a query (`lakeformation:GetDataAccess`, Athena query actions on the WDA workgroup, Glue catalog reads, S3 writes to the Athena results location). All table access comes from the Lake Formation grants. No IAM policy grants S3 Tables data access.
- The roles are created in both modes, so switching `identity_mode` stays a config change.

Trust policy sign-off: Matt Schiefelbein (InfoSec), by email, before F07-S04 deploys to the POC account.

Depends on F4 (tables in S3 Tables) and F6 (groups) for the POC deployment, not for this build story.

Out of scope: column masking (F07-S02), applying in the POC account (F07-S04).

## Acceptance criteria

1. Given a matrix file, when the code is synthesized, then each group gets SELECT and DESCRIBE only on its listed tables, and no group gets ALTER, DROP, INSERT or any data-location permission.
   - verify: `make test-lf-grants` passes (unit test over the synthesized grants). Target created by this story.
2. Given a table not in the matrix, when grants are generated, then no group gets access to it.
   - verify: the same test includes a table missing from the matrix.
3. Given `identity_mode: group_fallback`, when synthesized, then grants target one IAM role per group, and with `propagated` they target Identity Center groups.
   - verify: the test runs both modes.
4. Given the sandbox, when deployed, then a member of `sg-wda-users-well` can list MEPWELL tables and cannot list MEPS_ARIES tables.
   - verify: `scripts/test-lf-grants.sh --env sandbox` exits 0. Script created by this story.
5. Given a matrix file, when the code is synthesized, then there is exactly one `wda-grp-<group>` role for each data-access group in the matrix and none for any other group, and each role's trust policy has exactly one statement: `Effect: Allow`, action `sts:AssumeRole` only, principal this account's root only, and one condition, `ArnEquals` on `aws:PrincipalArn` equal to `arn:aws:iam::<account>:role/<tool_lambda_role_name>`.
   - verify: `make test-lf-grants` includes a role-set test and a trust-policy test. The trust-policy test fails on a second statement, another action, another principal, a missing or different condition, `ArnLike`, or a wildcard in the ARN.
6. Given a synthesized `wda-grp-*` role, when its IAM policies are inspected, then none grants S3 or S3 Tables data access to table locations, and none allows `lakeformation:GrantPermissions`, `lakeformation:PutDataLakeSettings` or any IAM write action.
   - verify: the same test checks the synthesized policy documents.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-10 | A+C | Approved table list | Dummy tables |
| DEP-16 | A+C | Signed matrix | Sandbox matrix |
| DEP-27 | E | Identity mode | Both modes built; `group_fallback` is the build default (RAID D-18) |

## Evidence

Test output, including the synthesized `wda-grp-*` trust policies for InfoSec sign-off.

## Status log

- 2026-11-19: created
- 2026-11-19: depends on F02-S12 (project CDK app and baseline lookup in Code)
- 2026-12-09: scope extended to create the `wda-grp-<group>` fallback roles (owner Venkat). Previously no story created them; F07-S01 granted to them and F08-S02 assumed them. Added criteria 5 and 6.
