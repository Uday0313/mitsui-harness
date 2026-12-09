---
id: F02-S16
feature: F2
title: Deploy the Code repository through GitHub Actions with OIDC behind the baseline gate
tier: integrate
executor: mixed
owner: Venkat
repo: project-mep-AWS-Code
status: blocked
sow: D2
due: 2026-12-08
blocked_by: [DEP-25]
depends_on_stories: [F02-S09, F02-S12, F02-S15]
params: [github_oidc_issuer_url, aws_home_region]
human_gates: [Mitsui GHE repository admin creates the protected poc environment in project-mep-AWS-Code, Venkat provisions the Code deployment role through CapNexusDeploymentRole, named poc reviewer approves each deployment]
---

## Story

As Venkat (DevOps), I want `project-mep-AWS-Code` to deploy to the POC account from `main` through GitHub Actions with OIDC, only after the latest baseline deployment succeeded, so that every project stack (DMS, load, catalog, Lake Formation, tools, assistant, bot) has a working delivery path.

## Context

RAID I-14 and decision D-19 (2026-12-05). D-16 moved the baseline (F02-S09) to GitHub Actions with OIDC. The Code repository still has the CodePipeline CodeConnections source from F02-S12, whose `ghe.com` support is unverified (I-12). D-19 replaces it with the same GitHub Actions OIDC pattern, so I-12 no longer blocks anything.

Every integrate story in `project-mep-AWS-Code` that deploys (F04-S09, F05-S05, F07-S04, F08-S05, F08-S06, F09-S06, F10-S04, F11, F12) depends on this story.

The `BaselineReady` rule from ADR 0002 stays: before any Code deployment, the latest baseline deployment succeeded and the baseline SSM values under `/mep/baseline/*` are readable. The current gate checks the latest baseline CodePipeline execution. This story redefines it against the baseline GitHub Actions workflow run in `project-mep-AWS-Infrastructure`.

OIDC trust uses the immutable subject verified 2026-12-02: issuer `https://token.actions.mepusa.ghe.com`, subject prefix `repo:MEPUSA@400671/project-mep-AWS-Code@4001451`, environment `poc`. RAID I-13 found no RCP exception is needed.

Out of scope: Infrastructure repository changes beyond reading its workflow status, application stacks, real Mitsui values. Harness steering must already say GitHub Actions OIDC (RAID I-15) before this story runs.

## Acceptance criteria

1. Given the workflow as code, when CI runs, then a `deploy` job exists that runs only on `main`, uses environment `poc`, assumes the Code deployment role with OIDC, and has no long-lived AWS keys.
   - verify: `npm test -- test/ci/deploy-workflow.test.ts` passes. Test created by this story.
2. Given the Code deployment role as code, when synthesized, then its trust policy accepts only the `github_oidc_issuer_url` issuer, audience `sts.amazonaws.com`, and the immutable subject for `project-mep-AWS-Code` with environment `poc`.
   - verify: `npm test -- test/pipeline/deploy-role.test.ts` passes. Test created by this story.
3. Given the latest baseline workflow run failed or the baseline SSM values are missing, when the deploy job starts, then it stops before `cdk deploy` with a clear message.
   - verify: `npm test -- test/pipeline/baseline-gate-actions.test.ts` passes (mocked run status and SSM). Test created by this story.
4. Given the CodePipeline CodeConnections source from F02-S12, when this story is done, then it is removed or disabled, and synth no longer needs `codeconnections_connection_arn`.
   - verify: `make synth` passes with `codeconnections_connection_arn` unset.
5. Given the protected `poc` environment and the role in the POC account, when a change merges to `main`, then the deploy job waits for the reviewer, then deploys the project foundation stack to 166390307071.
   - gate: Mitsui GHE admin creates the `poc` environment; the named reviewer approves the first deployment.
   - verify: the GitHub Actions run log shows a successful deploy, saved to evidence.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-25 | A+D | Protected `poc` environment in `project-mep-AWS-Code`; CapNexus has write, not admin | Criteria 1 to 4 run without it |
| DEP-26 | C+A | Spend limit raised to 2,000 USD | none |

## Evidence

Workflow run log and role trust policy export in `user-stories/evidence/F02/deploy/`.

## Status log

- 2026-12-05: created. Code delivery path decided as GitHub Actions with OIDC (RAID D-19). Closes the planning gap in I-14.
- 2026-12-09: The service desk reported the requested Code repository changes complete. The Code environment's exact name, main-only deployment rule, required reviewers and protected-environment OIDC `sub` still need verification. The POC account check recorded under F02-S09 found no IAM OIDC provider. The Code workflow's role trust and required permissions remain open.
