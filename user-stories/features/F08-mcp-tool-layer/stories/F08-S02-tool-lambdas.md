---
id: F08-S02
feature: F8
title: Build the four read-only tool Lambdas
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D5
due: 2026-12-02
blocked_by: []
depends_on_stories: [F08-S01]
params: [sme_descriptions_file, limit_list_tables_rows, limit_describe_columns_rows, limit_sample_rows_default, limit_sample_rows_max, limit_run_select_rows, timeout_list_describe_sample_s, timeout_run_select_s, athena_scan_cutoff_gb, identity_mode, tool_lambda_role_name]   # identity_mode and tool_lambda_role_name are proposed
human_gates: []
---

## Story

As Soma (solution architect), I want four small Lambda functions that implement the tool contract against Athena, so that the assistant and the Claude clients can discover tables, read descriptions, sample values and run SELECT queries, and nothing else.

## Context

Task list Week 3, Wed Dec 2 (CapNexus AI Engineer). One Lambda per tool (F08-S01 decision). The tools read the Glue Data Catalog for descriptions. Until SME descriptions arrive (F5, due Dec 10), use the placeholder descriptions in `sme_descriptions_file`.

The tools check SQL themselves as well (single SELECT, no write keywords). This is a third layer behind AgentCore Policy (F08-S04) and Lake Formation (F07-S07), not a replacement.

In the sandbox, test against dummy tables in the three databases and the sandbox OIDC provider.

`group_fallback` is the build default (RAID D-18). The `wda-grp-<group>` roles are created by F07-S01, not here. This story:
- names the tool Lambda execution role `tool_lambda_role_name`, the one principal the `wda-grp-*` trust policies allow;
- gives that role `sts:AssumeRole` on `arn:aws:iam::<account>:role/wda-grp-*` only, and no Lake Formation, Athena or S3 Tables data access of its own, so in `group_fallback` the tool cannot read data without assuming a group role;
- chooses the role from the group claims in the caller's validated token, using the selection rule in the F08-S01 contract. Open for F08-S01: a caller in more than one data group (for example `-well` and `-geo`) must still see every table their groups allow. One "highest-privilege" role does not give that, because Lake Formation grants are per table, not ranked. The proposed rule is to use the role of the caller's group that is granted the database being queried, and, for `list_tables`, to merge the results across the caller's group roles.

## Acceptance criteria

1. Given a sandbox user, when each tool is called with valid input, then `list_tables` returns only tables the user may see, `describe_columns` returns column names, types and descriptions, `sample_rows` returns up to `limit_sample_rows_default` rows (max `limit_sample_rows_max`), and `run_select` returns rows plus the SQL that ran.
   - verify: `make test-tools` passes (unit and sandbox integration tests). Target created by this story.
2. Given a SELECT returning more than `limit_run_select_rows` rows, when `run_select` runs, then the result is capped and flagged as truncated.
   - verify: the same test suite includes a cap test.
3. Given a query longer than `timeout_run_select_s`, when it runs, then the Athena query is cancelled and a timeout error is returned.
   - verify: the same test suite includes a timeout test.
4. Given non-SELECT or multi-statement SQL, when `run_select` is called, then it is rejected before reaching Athena.
   - verify: the same test suite includes a list of write and multi-statement cases.
5. Given `identity_mode`, when the tools call Athena, then `propagated` uses the caller's identity and `group_fallback` uses a group role and logs the user name, tool and SQL.
   - verify: tests run both modes with a stubbed identity layer.
6. Given `identity_mode: group_fallback`, when a caller's token has no data-access group, then the tool refuses before calling Athena; and when it has groups, the tool assumes only `wda-grp-*` roles for groups in that token.
   - verify: `make test-tools` includes a no-group case and a multi-group case, and asserts the assumed role ARNs.
7. Given the synthesized tool Lambda execution role, when its policies are inspected, then its only `sts:AssumeRole` resource is `wda-grp-*` and it has no Lake Formation, Athena or S3 Tables data permissions.
   - verify: the same suite checks the synthesized policy documents.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-17 | A | SME descriptions | Placeholder descriptions |
| DEP-27 | E | Identity mode | Both modes built; `group_fallback` is the build default (RAID D-18) |

## Evidence

Test output.

## Status log

- 2026-11-19: created
- 2026-12-09: `wda-grp-*` roles are created by F07-S01 (owner Venkat). This story owns only the assume side: added criteria 6 and 7 and the open multi-group selection question for F08-S01.
