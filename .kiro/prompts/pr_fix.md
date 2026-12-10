---
name: pr_fix
description: "Fix the accepted PR review findings, only in the change's own files, and commit once."
mode: "on-demand"
---

# Fix pull-request review findings

You are the **builder** agent. A pull-request review produced the findings below, and a human or the harness accepted them for fixing. Fix exactly these findings with the smallest correct change, then make ONE commit. Do not push, do not amend or rebase existing commits, and do not run any deploy, `cdk deploy`, `cdk diff` or other AWS-mutating command.

## Variables

findings: $1
allowed: $2
commit_subject: $3
base_ref: $4

## Instructions

- Read each finding under "findings": its `code`, `file`, `line`, `anchor` (the exact code line it is about), `detail` and `suggestion`. Open the file and read the surrounding code before you change anything. Line numbers may have shifted; find the code by its `anchor`.
- Fix the root cause the finding describes. The suggestion is a guide, not a script: if a better fix exists, use it and say so in the report.
- Do not silence a finding: do not delete or weaken a check, skip or loosen a test, widen a `catch`, add `|| true`, add an `eslint-disable` or `@ts-ignore`, or add a cdk-nag suppression without a written justification.
- Only change the files listed under "allowed" (the files this pull request already changes). You may also add or change test files and fixtures (under `test/`, `tests/` or named `*.test.*`) to cover a fix. Changing any other file makes the harness reject the commit. If a finding cannot be fixed inside these files, do not fix it: report it in `not_fixed` with the reason.
- When a fix changes behavior, add or update a test that fails without the fix.
- Follow the steering rules (`engineering-standards.md`, `testing.md`, `infra.md`, `project-context.md`). Keep the change minimal: no refactors, renames or formatting changes beyond what the findings need.
- Check your work before you commit, then fix what you broke:
  - In a code repository (`project-mep-AWS-Infrastructure` or `project-mep-AWS-Code`): `npm test`, `npm run lint`, `npm run build` and `npm run format:check` in that repository.
  - In the planning repository (the repository root): run the `user-stories/scripts/check-*.sh` scripts you touched or that read the files you changed, and their tests under `user-stories/scripts/tests/`. There is no `package.json` there.
  - The harness runs `scripts/validate.sh` after your commit in either case. Do not run `npm run synth` against AWS or any deploy.
- Commit once:
  - Run `git status --porcelain`. Stage every file you changed by explicit path with `git add <path>`. Never use `git add -A`, `git add .` or `git commit -a`.
  - Run `git diff --cached --name-only` and confirm only files you changed for these findings are staged.
  - Commit with `git commit -m "$3" -m "<one line per finding code you fixed>"`. Do not use `--no-verify`. If a hook rejects the commit, report its output and stop.
  - If you fixed nothing, make no commit and leave the working tree unchanged.
- After committing, `git status --porcelain` must be empty.
- The change is compared with `$4`.

## Input

### findings

$1

### allowed

$2

## Output contract (STRICT)

End your reply with exactly one block:

<<<FIXES>>>
{"fixed": ["<finding code>"], "not_fixed": [{"code": "<finding code>", "reason": "<why it was not fixed>"}], "tests": ["<test files added or changed>"], "commit": "<commit hash or empty>"}
<<<END FIXES>>>
