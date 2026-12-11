# Harness Studio

A local web app for working one user story at a time with the Kiro harness: pick the
suggested story, score readiness, run the `plan_build` loop with a live console, and review
and commit the result yourself.

## Start

From the repository root:

| Windows (PowerShell or cmd) | macOS / Linux (Terminal) |
|---|---|
| `.\studio` (or double-click `studio.cmd`) | `./studio.sh` |
| `.\studio 8780` for another port | `./studio.sh 8780` for another port |

The launcher sets `AEW_AUTO_APPROVE=1`, starts the server and opens http://127.0.0.1:8765 in
your browser. Stop it with Ctrl+C. The server binds to localhost only. Set
`STUDIO_NO_BROWSER=1` to skip opening the browser. Both launchers run:

```
AEW_AUTO_APPROVE=1  uv run --with-requirements harness/studio/requirements.txt python harness/studio/server.py
```

## One-time setup

| | Windows | macOS |
|---|---|---|
| Git | Git for Windows (provides Git Bash) | Xcode Command Line Tools or `brew install git` |
| uv | `winget install astral-sh.uv` | `brew install uv` |
| Node.js LTS with npm | `winget install OpenJS.NodeJS.LTS` | `brew install node` |
| Kiro CLI | install, then sign in | install, then sign in |
| Submodules | `git submodule update --init` | `git submodule update --init` |

Open a new terminal after installing so the tools are on PATH; the top bar of the page shows
a green badge for `kiro-cli`, `AEW_AUTO_APPROVE` and `npm` when each is found.

The validator (`scripts/validate.sh`) runs in bash on both platforms: Git Bash on Windows
(never WSL's bash), `/bin/bash` on macOS. It is written for bash 3.2, which macOS ships, and
for both GNU and BSD tools. Set `HARNESS_BASH` to use a different bash. Line endings are
pinned by `.gitattributes` (`*.sh`, `*.py` LF; `*.cmd` CRLF), so a Windows checkout with
`core.autocrlf=true` does not break the scripts.

## The harness is the brain

Studio is a UI over the harness. It does not decide what a step does:

| Concern | Harness code (also used by the CLI) |
|---|---|
| Which story is next | `harness/run_story.py` `runnable()` (same as `run_story.py list`) |
| Readiness, analysis, confidence | `harness/story_analysis.py` with `.kiro/prompts/analyze_story.md` (same as `run_story.py analyze`) |
| Preflight, branch, environment, repository preamble, review diff | `harness/run_story.py` `preflight()`, `prepare()`, `resume()`, `make_context()` |
| Every implementation step, including the agent's commits | `harness/drivers/run_plan_build.py` `run_step()` over `harness/workflows/plan_build.json` |

Studio adds only what a UI needs: it runs the workflow one step at a time to checkpoint the
loop context and `PlanBuildContext.state()` in harness-db, streams Kiro's events and the
validator output, can stop a run, can re-run from a chosen step, and ends with a human
approve/reject gate before anything is pushed. A run started in Studio and
`run_story.py run` produce the same steps, checks and commits.

## What it does

| Feature | How |
|---|---|
| Features, stories and next story | From `user-stories/features/*` through `run_story.py`. |
| Confidence score | **Readiness** (40%) and the Kiro **analysis** (60%), capped at 40% by an unfinished story dependency and at 60% by an open type C/D/E dependency (`story_analysis.py`). 80% or more starts without a reason; below that, you must record an override reason. |
| Live console | Server-sent events from harness-db: phases, steps, agent text, thinking (off by default), tool calls, permission denials and validator output. |
| Tokens | Per step, per run, per story and in total. **Kiro does not report token usage over ACP** (it bills credits account-side), so figures are estimated at about 4 characters per token from prompts, replies and tool payloads. They undercount the context Kiro re-sends on each tool turn. If Kiro ever reports usage, the real figures are used and the "estimated" label disappears. |
| harness-db | SQLite at `harness/studio/data/harness.db` (git-ignored): runs, steps, loop and harness state, and every console event. Kiro's raw audit logs go to `harness/studio/data/audit/`. |
| Resume and re-run | Every step is checkpointed. A stopped, failed or interrupted run (including a server restart) resumes at the first unfinished step, on its branch. **Re-run from step** runs a chosen step and all later ones again. `commit` is skipped when nothing is left to commit. |
| Branch | Suggested as `story/<ID>-<title-slug>` (the CLI default is `story/<ID>`), editable, created in the story's `repo:` from its current branch. |
| Commits | As the harness intends: the builder commits the tests (`commit_tests`), then the change once the reviewer agent says APPROVE (`commit`), on the story branch. The run then waits at **human review**: commits, verdict, findings and diff. Approve (ready to push) or reject. Approving also sets `status: done` in the story file and commits that one file (`Record <id> done`): on the story branch for a planning story, on the parent repository's current branch for a code story (skipped on `main`). Nothing is pushed. |

## PR review

**PR review** (top bar, or "PR review of <branch>" on a story's Review stage) reviews a change the
way a pull-request reviewer would, before you open the PR, and fixes what must be fixed. The steps
live in `harness/pr_review.py` and `.kiro/prompts/pr_review.md`, `pr_verify.md`, `pr_fix.md`.

| Step | What happens |
|---|---|
| scope | The diff of the checked-out branch against its base (default: where it left `origin/main`), with or without uncommitted work, split by file so nothing is truncated. Lockfiles and build output are listed, not reviewed. |
| check | `scripts/validate.sh` on that repo. Each failing stage (or a validator that fails before its stages) is a **critical** finding. |
| review | Kiro `reviewer` (read-only): findings with severity critical, major, minor or nit, file, line, the quoted code line, and a suggested fix. |
| verify | **Claude Code**, read-only (only Read, Grep and Glob exist in its session): confirms or rejects every finding, can correct the severity, and adds critical or major issues Kiro missed. In fix rounds it judges whether each fix really resolved its finding. |
| triage | Critical and major findings are fixed (automatically, or after you choose). |
| fix_N | Kiro `builder` fixes only the accepted findings, only in the files the change already touches (plus tests), and makes one commit. The harness rejects a commit that touches other files or leaves files behind. |
| report | Verdict (**ready for PR**, **blocked** or **stalled**) and a Markdown summary to paste into the PR description. |

**It cannot loop forever.**
- **Round limit:** at most 2 fix rounds (`PR_REVIEW_MAX_ROUNDS`, 0 to 3 per review). After that, the remaining findings are yours to decide.
- **Scoped re-review:** fix rounds re-review only the fix diff. A new finding outside the fix diff is recorded as *late* and never blocks.
- **No-progress stop:** a round that does not reduce the open critical/major count stops the loop (*stalled*).
- **Settled decisions carry over:** a human decision (won't fix with a reason, false positive, deferred) is saved by fingerprint. It is passed to later reviews of the branch as settled, and re-applied when the same issue comes back in other words.
- **Never fixed automatically:** frozen harness files (answer key), which Kiro may not edit, and story files (`user-stories/features/*/stories/*.md`), which record your decisions. Findings there are left for you; accept a story-file finding to have Kiro fix it.
- **Only the verifier closes a finding:** a fix counts only when Claude confirms it. Kiro saying "resolved" is not enough.
- **What blocks:** only verified critical and major findings. Minor and nit findings are recorded and shown but never block.

**harness-db** keeps each review in `pr_reviews` (repo, branch, base, options, rounds, verdict and
counts) and each finding in `pr_findings` (severity, location, source, verification, status,
who decided and why, the commit that fixed it). The console, steps and tokens use the usual `runs`,
`steps` and `events` tables (`kind = pr_review`). Claude reports its tokens exactly.

**Setup:** install Claude Code and sign in (`claude`). Without it, set `PR_REVIEW_VERIFIER=kiro` to
verify with the Kiro reviewer instead (weaker: the same model checks itself). Fix rounds need
`AEW_AUTO_APPROVE=1`, a working branch (never `main`) and a clean working tree. Review only (0
rounds) works anywhere. Other settings: `PR_VERIFY_MODEL`, `PR_VERIFY_TIMEOUT` (seconds, default
1800), `CLAUDE_CLI_PATH`.

## Files

`server.py` (FastAPI and SSE), `runner.py` (step-by-step orchestration over the harness,
Kiro event capture), `catalog.py` (read-only story views for the page), `db.py`
(harness-db), `static/` (the page). Kiro agents may not edit this folder: it is in the
answer key (`harness/answer-key.txt`).
