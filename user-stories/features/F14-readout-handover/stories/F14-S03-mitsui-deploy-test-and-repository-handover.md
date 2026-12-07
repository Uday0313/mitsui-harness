---
id: F14-S03
feature: F14
title: Prove a Mitsui engineer can deploy and hand over repository access
tier: integrate
executor: mixed
owner: Venkat
repo: planning
status: blocked
sow: D11
due: 2026-12-17
blocked_by: [DEP-25, DEP-28]
depends_on_stories: [F02-S09, F02-S16, F14-S01]
params: [repo_home_url, github_oidc_issuer_url]   # proposed: it_operations_owner
human_gates: [A Mitsui engineer runs a deployment, Mitsui repository admin confirms admin rights are with Mitsui]
---

## Story

As Venkat (DevOps), I want a Mitsui engineer to run a deployment from both repositories by following the runbook, so that criterion 2 is proven and Mitsui can operate the code after handover.

## Context

Task list Week 5, Thu Dec 17. Both repositories stay on MEPUSA.ghe.com (Noah Jackson, 2026-11-30, DEP-25), so there is no repository move. Deployments use GitHub Actions with OIDC and the protected `poc` environment (D-16, F02-S09 for Infrastructure, F02-S16 for Code). The handover is about people: who approves `poc` deployments and who holds repository admin.

## Acceptance criteria

1. Given the runbook, when a Mitsui engineer triggers the Infrastructure and Code deployment workflows, then both succeed with a Mitsui reviewer approving the `poc` environment.
   - verify: `gh run list --workflow deploy` on both repositories shows a successful run started by the Mitsui engineer.
   - gate: a Mitsui engineer runs the deployment.
2. Given the `poc` environment, when handed over, then its required reviewers are Mitsui people only.
   - gate: Mitsui repository admin confirms the reviewer list.
3. Given repository access, when handed over, then admin rights sit with Mitsui and CapNexus access is listed for removal in F14-S06.
   - gate: Mitsui repository admin confirms.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-25 | A+D | Protected `poc` environment and admin on MEPUSA.ghe.com | none |
| DEP-28 | A+C | Named IT operations owner and engineer | none |

## Evidence

Workflow run links and the reviewer list in `user-stories/evidence/F14/deploy-handover.md`.

## Status log

- 2026-12-05: created
