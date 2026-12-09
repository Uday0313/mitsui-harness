---
id: F02-S09
feature: F2
title: Deploy the baseline through the pipeline and test the budget alert
tier: integrate
executor: mixed
owner: Venkat
repo: project-mep-AWS-Infrastructure
status: blocked
sow: D2
due: 2026-11-20
blocked_by: [DEP-25, DEP-26]
depends_on_stories: [F02-S02, F02-S03, F02-S04, F02-S07]
params: [repo_home_url, billing_contact_email, budget_monthly_usd, github_oidc_issuer_url]
human_gates: [Venkat provisions the OIDC provider and deployment role through CapNexusDeploymentRole, Mitsui GHE.com administrator configures the protected poc environment, named poc reviewer approves each deployment, billing contact confirms the test alert]
---

## Story

As Venkat (DevOps), I want the baseline deployed into the POC account from the Infrastructure repository's `main` branch by a GitHub Actions workflow that assumes an AWS role through OIDC, behind the protected `poc` environment, so that every POC resource comes from code, deployments need a person's approval, and nothing is clicked in the console.

## Context

F2 criteria 3, 4 and 5. Task list Thu Nov 19 (pipeline skeleton, Budgets alert). The repository is `project-mep-AWS-Infrastructure` on `MEPUSA.ghe.com`: Noah Jackson confirmed on 2026-11-30 that both repositories stay there. The deployment mechanism is GitHub Actions with OIDC (RAID D-16, decided 2026-12-01, see below). The POC account is `166390307071`, reached through `CapNexusDeploymentRole` (RAID D-15). It is also the Identity Center delegated admin account. It is the deployment target for the baseline and the project. Blank Canvas `108953016877` is not used.

## Deployment decision (RAID D-16, decided 2026-12-01)

**Decision.** Soma Muniyappa replied on 2026-12-01: "let use GitHub action with OIDC".
S09 deploys the baseline with a GitHub Actions workflow in
`MEPUSA/project-mep-AWS-Infrastructure` that runs from `main`, through the protected
`poc` environment, and assumes an AWS deployment role through OIDC. The workflow stores
no AWS access keys or secrets.

**What does not change.**
- The validation CI from F02-S14 (Infrastructure) and F02-S15 (Code) stays as it is:
  `ci.yml` stays credential-free, and its checker and tests are not changed. The deploy
  workflow is a separate file (for example `.github/workflows/deploy.yml`). The S14 tests
  read only `ci.yml`.
- The existing pipeline code (CDK Pipelines with a CodeConnections source, F02-S02) is
  not changed by this planning change. S09 no longer depends on deploying it. How the
  deploy workflow selects the baseline stacks, and whether the CodePipeline stack stays in
  the app, are decided in S09's implementation plan.

**Source compatibility (RAID I-12) is no longer an S09 blocker.** AWS documents
CodeConnections support for GitHub Enterprise Cloud with data residency (`*.ghe.com`),
but warns that not every AWS service that uses CodeConnections supports that provider
type yet
([Create a connection to GitHub Enterprise Cloud with data residency](https://docs.aws.amazon.com/dtconsole/latest/userguide/connections-create-ghec-dr.html)).
CodePipeline compatibility with `MEPUSA.ghe.com` stays unverified. It now matters only
for the Code repository's existing pipeline (F02-S12), tracked in RAID I-12 and I-14.
S09 needs no CodeConnections approval and no `codeconnections_connection_arn`.

**Code repository follow-up (RAID I-14), outside S09.** Plan the Code repository's
delivery separately: either verify its CodePipeline source (I-12) or move it to an
equivalent GitHub Actions OIDC deployment. Either way, keep the `BaselineReady` behavior:
before any Code deployment, check that the latest baseline deployment succeeded and that
the baseline SSM values (`/mep/baseline/*`) are readable. The current gate checks the
latest baseline *CodePipeline* execution. Once the baseline deploys through GitHub
Actions, that check has to be redefined against the baseline deployment that actually
runs.

## OIDC trust constraints (proposed until verified)

| Constraint | Proposed value |
|---|---|
| Issuer | `https://token.actions.mepusa.ghe.com` (`github_oidc_issuer_url`; verified 2026-12-02, see below) |
| Audience | `sts.amazonaws.com` |
| Repository | `MEPUSA/project-mep-AWS-Infrastructure` |
| Ref | `refs/heads/main` |
| Environment | `poc`, protected: deployment restricted to `main` and the intended human approval |

Before the trust policy is finalized, verify the enterprise's actual issuer
configuration and the actual `sub` claim format, including any immutable repository or
owner IDs it contains. Do not guess IDs, and do not build `sub` by concatenating the
branch and environment.

What AWS documents (checked 2026-12-01): the
[AWS STS service authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_sts.html),
and its programmatic version (`https://servicereference.us-east-1.amazonaws.com/v1/sts/sts.json`),
list the condition keys `token.actions.${Domain}.ghe.com:repository`,
`token.actions.${Domain}.ghe.com:ref` and `token.actions.${Domain}.ghe.com:environment`
as String keys for `sts:AssumeRoleWithWebIdentity`. The same list also has
`repository_id`, `repository_owner_id`, `enterprise_id`, `actor`, `actor_id`,
`job_workflow_ref` and `workflow`.

Verified 2026-12-02 (Soma Muniyappa; read-only `gh api` on `mepusa.ghe.com` and the public
OIDC discovery document):
- Issuer: the discovery document at `https://token.actions.mepusa.ghe.com/.well-known/openid-configuration`
  returns `issuer` `https://token.actions.mepusa.ghe.com`, so `${Domain}` is `mepusa`.
- `sub` format: `repos/MEPUSA/project-mep-AWS-Infrastructure/actions/oidc/customization/sub` returns
  `use_default: true`, `use_immutable_subject: true`, `sub_claim_prefix`
  `repo:MEPUSA@400671/project-mep-AWS-Infrastructure@4001426`. The IDs match the repository API
  (`repository_id` 4001426, `repository_owner_id` 400671). A trust condition on
  `repo:MEPUSA/project-mep-AWS-Infrastructure:...` (without IDs) would never match.
- The discovery document lists the `repository_id`, `repository_owner_id`, `environment` and `ref`
  claims. The exact `sub` string a `poc` job receives is still confirmed from a real token
  before the trust policy is final (rule above: do not build it by concatenation).
- The repository has no environments yet. CapNexus has write, not admin, so a Mitsui
  repository admin creates `poc` (DEP-25). `main` has no branch protection or ruleset (Soma
  Muniyappa, 2026-12-02), so a direct push to `main` could be deployed. Requested from Mitsui with `poc`.

Before 2026-12-02 the following was not verified: that Mitsui's enterprise uses the default issuer
`https://token.actions.mepusa.ghe.com` (so that `${Domain}` is `mepusa`), the actual `sub`
format, the repository and owner IDs, and whether the `poc` environment and its
protection rules exist. These come from Mitsui's GHE.com configuration and must be
checked there. See also the
[GitHub OIDC reference](https://docs.github.com/en/enterprise-cloud@latest/actions/reference/security/oidc).

**RCP assessment (RAID I-13): closed 2026-12-02.** Soma read the RCPs on the account path (read-only `organizations` calls,
`evidence/F02/preflight/rcp-check-2026-12-02.txt`). The only custom RCP, `p-02cetnk7gq` at the root, denies `sts:*` only for
callers with an `aws:PrincipalArn` outside the organization or with an outside `aws:SourceAccount`. `AssumeRoleWithWebIdentity`
is unsigned and carries neither key, so no exception is needed. The first OIDC run confirms it. The original text follows.

Original: **Open OIDC dependency: Mitsui RCP assessment (RAID I-13).** Mitsui must confirm whether
an applicable organization resource control policy (RCP) restricts
`sts:AssumeRoleWithWebIdentity` for this provider, and whether an exception is needed.
CapNexusDeploymentRole previously needed an RCP exception (reported by Venkat,
2026-12-01). That is not evidence about OIDC: it is not assumed that OIDC needs an
exception, or that one is granted. With D-16 decided, this assessment is a prerequisite
for S09.

## Initial provisioning of the OIDC provider and deployment role

The workflow cannot assume a role that does not exist yet, so the provider and role are
created once, before the first workflow run, through access that is already authorized:

1. The IAM OIDC provider and the deployment role are defined in the Infrastructure CDK
   app as their own stack (for example a GitHub OIDC trust stack). The stack is reviewed
   in a pull request and passes the F02-S14 validation CI like any other change.
2. After that pull request is merged, Venkat deploys this one stack from the merged
   `main` commit into `166390307071`, us-east-1. He uses `CapNexusDeploymentRole`
   (RAID D-14, D-15), the same authorized access used for the 2026-11-30 CDK bootstrap.
   This is a human deploy from code, not a console change. Agents never run it.
3. Venkat records read-only evidence that the provider and role match the template
   (criterion 3).
4. The deploy workflow is not meant to deploy or change the trust stack. Later changes
   to the trust stack follow steps 1 to 3. Keeping the trust stack separate does not by
   itself stop the workflow from changing its own trust or permissions. The workflow's
   deployment path runs CloudFormation with the CDK bootstrap execution role, and that
   role can change IAM resources in the account, including the OIDC provider and the
   deployment role. The protection has to come from restricting the permission chain
   below. The implementation plan confirms both the split and those restrictions.

Before step 2 can run:
- the issuer, `sub` format and any IDs are verified;
- ~~Mitsui has given its RCP assessment (I-13);~~ done 2026-12-02 (see above);
- Mitsui's SCPs and RCPs allow `CapNexusDeploymentRole` to create the IAM OIDC provider
  and the role (not verified);
- the complete permission chain below is reviewed and restricted.

**Deployment permission chain (open).** Review and restrict every link the workflow can
reach, not only the OIDC role:

1. **OIDC deployment role.** It may only assume the specific CDK bootstrap roles the
   deployment needs, and holds no other permissions.
2. **Assumable CDK bootstrap roles.** These are the deploy, file-publishing and any
   image-publishing or lookup roles. Their names and the bootstrap qualifier come from the
   `CDKToolkit` stack of the 2026-11-30 bootstrap, not from assumptions. Check what each
   one can do and who it trusts.
3. **CloudFormation execution role.** Its permissions bound what any deployed template
   can change. The CDK default bootstrap gives it AdministratorAccess unless the
   bootstrap was customized. This is not verified for the 2026-11-30 bootstrap. If it is
   broad, the workflow can modify the OIDC provider and the deployment role through
   CloudFormation, and it needs restricting.
4. **`iam:PassRole` paths.** Find every role that can pass the execution role or any
   other role to CloudFormation or other services, and limit each to the intended
   roles and services.

The controls have to stop the OIDC provider and the deployment role from being modified
through this deployment path. Examples are a restricted execution role, a permissions
boundary, an explicit deny on those resources, or an SCP. Which controls to use is
decided in the implementation plan. Changing the bootstrap or the execution role is a
human step through authorized access, like the bootstrap itself. Any wildcard needs a
cdk-nag suppression with a written
reason (architecture-3).

## Confirmed facts (recorded 2026-12-01)

- **Repository home.** Noah Jackson confirmed on 2026-11-30 that both existing
  repositories, `project-mep-AWS-Infrastructure` and `project-mep-AWS-Code`, stay on
  `MEPUSA.ghe.com`. This settles where the code lives. DEP-25 stays open for Mitsui's
  GHE.com configuration for OIDC: the protected `poc` environment and the issuer and
  claim details.
- **Billing contact.** `IT.Procurement@mitsui-ep.com` (`billing_contact_email`). DEP-26
  stays open: the monthly budget amount is now set (`budget_monthly_usd` = 450, Soma's
  decision on the 2026-12-01 call), but Mitsui's budget approval is not recorded. Mitsui
  has not answered which budget-deny SCPs are attached or what their thresholds are.
- **CDK bootstrap.** The `CDKToolkit` stack reached `CREATE_COMPLETE` in account
  `166390307071`, us-east-1, on 2026-11-30, as shown in CLI output supplied by Venkat.
  This confirms the bootstrap only. Baseline/project deployment and deployment-pipeline
  execution are not verified by this bootstrap evidence.
- **Project tag.** Soma confirmed `mep-wda-poc` as the project tag on the 2026-12-01 call.
  It is not a formal Mitsui accounting code. Venkat originally selected it as the
  cost-center tag value. The tag config fields are not in `config/parameters.md`, and
  `tag_cost_center` still holds `TBD` in both repositories; changing it is a separate
  config change.

## Planning clarifications (2026-12-01)

- **Schedule.** The due date 2026-11-20 has passed. S09 needs rescheduling; no
  replacement date has been agreed, so the `due` field is left as it is.
- **F02-S07.** S09 keeps its dependency on F02-S07, which is `blocked` on DEP-02
  (`in-progress`). DEP-02 is not listed in S09's `blocked_by`, but it applies through
  S07: S09 cannot be done until S07 is done or Soma changes the dependency.
- **Harness steering (RAID I-15).** The frozen steering files say deployment goes through
  the CDK Pipelines pipeline (`.kiro/steering/infra.md` commands_scripts-2, and
  `engineering-standards.md`). D-16 replaces that for the baseline with a GitHub Actions
  workflow that runs `cdk deploy` behind the protected `poc` environment. D-16 is already
  decided, so no further architecture decision is needed. The remaining work is to align
  the frozen steering through the authorized harness maintenance process before S09 is
  implemented. Steering changes require that authorized maintenance process; this planning change does not edit the steering.
- **Live `cdk diff` (criterion 4).** Agents never run it, and the credential-free GitHub
  Actions CI (F02-S14, F02-S15) is built to reject it. After a deployment it is run by a
  job in the approved deploy workflow in the protected `poc` environment, or by Venkat
  with deployment credentials. The output is saved as evidence.
- **KMS check helper (criterion 6).** S09 changes `project-mep-AWS-Infrastructure`, so the
  helper follows that repository's standards, not the planning repository's Bash
  checkers. It is TypeScript at `scripts/check-kms-usage.ts`, with the story header
  comment and the structured JSON logger. It makes read-only AWS calls, exits non-zero
  on any finding, and writes a dated JSON evidence file to `evidence/F02/pipeline/` in
  the Infrastructure repository. That default directory is the same pattern as
  F02-S05's `evidence/F02/teardown/`. Unit tests mirror it under `test/scripts/` with
  fake AWS responses. The rules require an npm script before the helper is used
  (commands_scripts-1), and the `scripts` section of `package.json` is protected by the
  validator. Adding it needs a human-unlocked harness change (open decision). Venkat
  runs the helper against the account; agents and CI do not.
- **`codeconnections_connection_arn`.** Not used by S09 (D-16). It stays in
  `config/parameters.md` for the existing F02-S12 Code pipeline (I-12, I-14).
- **Baseline contract (F02-S13).** S13 publishes the `/mep/baseline/*` SSM parameters and
  depends on F02-S03, F03-S02 and F03-S04. It is `ready` in this checkout; completion
  and deployment evidence are not recorded. S09 deploys the KMS, logging and budget
  baseline and does not need the
  contract, so S13 is not added to S09's dependencies. Adding it would make S09 wait on
  the network stories, and F03-S05 already depends on S09. ADR 0002 ("Order") requires
  Infrastructure to deploy before Code. The contract is therefore published by deploying
  S13 through the baseline delivery flow after S09 has established it, and before the
  first Code deployment. The Code repository's replacement for the `BaselineReady` gate
  must enforce this at deploy time by reading the parameters (RAID I-14).

## Acceptance criteria

1. Given the OIDC trust stack in the Infrastructure CDK app, when it is synthesized, then it defines one IAM OIDC provider for the verified issuer (`github_oidc_issuer_url`) with client ID `sts.amazonaws.com`, and one deployment role whose trust policy allows only `sts:AssumeRoleWithWebIdentity` from that provider, with `aud` = `sts.amazonaws.com` and the verified repository, `refs/heads/main` and `poc` environment conditions.
   - verify: CDK assertion tests (`Template.fromStack`) check the provider URL and client ID and every trust condition. Negative assertions reject a missing or wildcard repository, ref or environment condition, any other repository, and a `sub` value built by concatenating branch and environment.
2. Given the deployment permission chain (OIDC deployment role, assumable CDK bootstrap roles, CloudFormation execution role and `iam:PassRole` paths), when it is reviewed, then the OIDC role can only assume the specific bootstrap roles it needs and holds no other permissions, no IAM user or access key is created, and controls stop the OIDC provider and the deployment role from being modified through the workflow's deployment path.
   - verify: CDK assertion tests on the OIDC role policy, and a resource count of zero for IAM users and access keys; cdk-nag shows no unsuppressed findings.
   - verify: evidence of the controls that protect the OIDC provider and the deployment role from modification through the deployment path. This is the reviewed permissions of the bootstrap roles and the CloudFormation execution role, the `iam:PassRole` paths, and the restriction applied (for example a restricted execution role, permissions boundary, explicit deny or SCP), as read-only output or a policy listing saved in `evidence/F02/pipeline/`.
3. Given the reviewed trust stack, when Venkat provisions it once from the merged `main` commit, then the provider and role in `166390307071` match the synthesized template.
   - verify: read-only `aws iam get-open-id-connect-provider` and `aws iam get-role` output saved as evidence.
   - gate: Venkat provisions the stack through `CapNexusDeploymentRole`. Agents never deploy it.
4. Given a push to `main` in `MEPUSA/project-mep-AWS-Infrastructure`, when the deploy workflow runs, then its deploy job runs in the protected `poc` environment, waits for a required reviewer, assumes the deployment role through OIDC with no stored AWS keys or secrets, and deploys the baseline stacks (KMS, logging, budget) to `166390307071`, us-east-1, with no manual step other than the approval. A second run for the same commit makes no changes.
   - verify: the workflow run link shows the approval and a successful deploy for the pushed commit, and `cdk diff` against the POC account shows no difference after the run. `cdk diff` is run by the approved deploy workflow job or by Venkat, never by an agent or the credential-free CI.
   - gate: a Mitsui GHE.com administrator configures the `poc` environment (deployment branches limited to `main`, required reviewers named), and a named `poc` reviewer approves the deployment.
5. Given a workflow run from another branch, from a pull request, or from a job without the `poc` environment, when it requests the deployment role, then the role cannot be assumed.
   - verify: the trust-policy assertion tests in criterion 1, plus evidence of the `poc` environment protection settings (deployment branches limited to `main`, required reviewers). A live negative test is run only if it is authorized.
6. Given the deployed key, when Secrets Manager and log groups in the account are listed, then each uses the customer-managed key.
   - verify: the TypeScript helper `scripts/check-kms-usage.ts` (Infrastructure repository) exits 0 and writes its dated JSON evidence to `evidence/F02/pipeline/`. Helper is created by this story.
7. Given the deployed budget, when a test notification is sent, then the billing contact receives it.
   - gate: the billing contact confirms receipt. Screenshot or reply saved as evidence.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-25 | A+D | Repository home (confirmed: `MEPUSA.ghe.com`, Noah Jackson, 2026-11-30) and Mitsui's GHE.com configuration for OIDC: the protected `poc` environment with its reviewers, and confirmation of the issuer, `sub` format and any IDs. No CodeConnections approval is needed for S09 | `repo_home_url` (set), `github_oidc_issuer_url` |
| DEP-26 | C+A | Budget approval, amount and billing contact. Billing contact set; monthly amount set (450 USD, Soma, 2026-12-01 call); budget approved, AWS-funded POC (Soma, 2026-12-02); BudgetsSpendLimitDeny* SCPs apply to the POC account, raise to 2,000 USD requested from Noah Jackson 2026-12-02, not yet confirmed | `budget_monthly_usd` (set), `billing_contact_email` (set) |
| DEP-02 (through F02-S07) | D+B | F02-S07 done | none |

Open items not yet in the dependency register (its checker accepts only DEP-01 to
DEP-29), tracked in the RAID log:

| RAID | Type | What the story needs | Status |
|---|---|---|---|
| I-13 | C | Mitsui's RCP assessment for `sts:AssumeRoleWithWebIdentity` with the GitHub Actions OIDC provider, and whether an exception is needed | open |
| I-15 | E | Align the frozen harness steering with the decided D-16 through the authorized harness maintenance process (no new architecture decision) | open |
| D-16 | E | Deployment option: GitHub Actions with OIDC (Soma Muniyappa, 2026-12-01) | closed |

Not S09 blockers: I-12 (CodePipeline source compatibility, now only for the Code
pipeline) and I-14 (Code repository delivery follow-up).

Other open prerequisites: review and restriction of the complete deployment permission
chain (OIDC role, CDK bootstrap roles and qualifier, CloudFormation execution role,
`iam:PassRole` paths); whether Mitsui's SCPs and RCPs allow the provider and role to be
created; the KMS helper's protected npm-script change; rescheduling.

## Evidence

Workflow run link with the `poc` approval, `cdk diff` output, the provider and role read-back, KMS check output and the budget alert confirmation, in `evidence/F02/pipeline/`.
That directory is in `project-mep-AWS-Infrastructure`, the repository this story changes, following F02-S05's `evidence/F02/teardown/`.

## Status log

- 2026-11-19: created
- 2026-11-30: POC account is `166390307071` (RAID D-15). Blank Canvas `108953016877` is not used.
- 2026-12-01: recorded that CodePipeline source compatibility with `MEPUSA.ghe.com` is unverified (RAID I-12), the proposed GitHub Actions OIDC option and its trust constraints pending Soma's decision (RAID D-16), the open Mitsui RCP assessment (RAID I-13) and the F02-S12 follow-up (RAID I-14). No OIDC, deployment or source-fetch verification has been done.
- 2026-12-01: recorded Noah Jackson's 2026-11-30 repository-home confirmation, the billing contact, the 2026-11-30 CDK bootstrap (bootstrap only) and the cost-center tag status, and verified the documented GHE.com STS condition keys. Added planning clarifications for S07, live `cdk diff`, the KMS helper, the conditional connection ARN and the S13 contract. Needs rescheduling; no new due date agreed. Still blocked.
- 2026-12-01: recorded Soma's decisions from the 2026-12-01 call: monthly budget amount 450 USD (`budget_monthly_usd` set) and `mep-wda-poc` confirmed as the project tag (not a formal Mitsui accounting code). DEP-26 stays open for Mitsui's budget approval and the budget-deny SCP answers. D-16 is still pending; S09 is still blocked.
- 2026-12-01: D-16 decided: Soma Muniyappa replied "let use GitHub action with OIDC". Rewrote the story, criteria and human gates for a GitHub Actions OIDC deployment from Infrastructure `main` through the protected `poc` environment, and documented how Venkat provisions the OIDC provider and deployment role through `CapNexusDeploymentRole`. Removed CodeConnections approval, `codeconnections_connection_arn` and I-12 as S09 blockers; I-12 and I-14 stay open for the Code pipeline. Issuer and claims, role permissions, the RCP assessment (I-13), the steering change (I-15), F02-S07, DEP-25, DEP-26 and rescheduling stay open. S09 is still blocked.

- 2026-12-01: PR #22 review. Removed the claim that a separate trust stack stops the workflow from widening its own trust or permissions. Added the requirement to review and restrict the complete deployment permission chain (OIDC role, CDK bootstrap roles, CloudFormation execution role, `iam:PassRole` paths). Criterion 2 now requires evidence of the controls that protect the OIDC provider and deployment role from modification through that path. Clarified that I-15 is steering alignment for the decided D-16, not a new architecture decision. S09 is still blocked.

- 2026-12-02: DEP-26 budget approved (AWS-funded POC, Soma Muniyappa). The BudgetsSpendLimitDeny* SCPs apply to the POC account; Soma asked Noah Jackson to raise the spend limit to 2,000 USD. DEP-26 stays in-progress until Noah confirms. SCP p-qsjzj34m no longer blocks the services (RAID R-04 closed).

- 2026-12-02: verified the OIDC issuer (`https://token.actions.mepusa.ghe.com`) and the immutable `sub` prefix with owner ID 400671 and repository ID 4001426 (read-only GitHub API). No `poc` environment exists yet; a Mitsui repository admin creates it (DEP-25).

- 2026-12-02: RAID I-13 closed. The root RCP p-02cetnk7gq does not apply to AssumeRoleWithWebIdentity (no aws:PrincipalArn, no aws:SourceAccount); no exception needed. Evidence: evidence/F02/preflight/rcp-check-2026-12-02.txt.
- 2026-12-09: The service desk reported the requested GitHub changes complete for both repositories. Its screenshot shows `validate` as a required check. The Infra environment was created as `POC`, while this story specifies `poc`. The exact OIDC `sub` for the protected-environment job, the main-only deployment rule and the required reviewers still need verification.
  - The POC account returned zero IAM OIDC providers. No listed role explicitly named `sts:AssumeRoleWithWebIdentity` in its trust policy. GitHub OIDC deployment is still pending.
  - All five `cdk-hnb659fds` bootstrap roles for `us-east-1` were present: deploy, file-publishing, image-publishing, lookup and cfn-exec. Their effective permissions and which roles the workflow needs still require review. Confirmation of the DEP-26 increase to USD 2,000 is pending.
