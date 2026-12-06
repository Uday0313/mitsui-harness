---
id: F09-S05
feature: F9
title: Build the question-set evaluation harness
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D6
due: 2026-12-07
blocked_by: []
depends_on_stories: [F09-S02]
params: [question_set_file]
human_gates: []
---

## Story

As Soma (solution architect), I want a script that runs the question set through the assistant and writes a scoring sheet, so that tuning and the F13 evaluation use the same repeatable run.

## Context

Feature F9 criterion 2 and F13 criterion 1. The script reads `question_set_file` (question, expected answer, data date, tables, owner, held-back flag), runs each question through the assistant, and writes the answer, SQL, tables used, row count and time per question. Held-back questions are skipped unless `--include-held-back` is passed, so they are not used for tuning. SMEs score the sheet; the script does not judge correctness.

## Acceptance criteria

1. Given a question-set file, when the script validates it, then a missing column or a duplicate question ID fails with the row number.
   - verify: `make test-eval` passes the validation tests. Target created by this story.
2. Given a sandbox question set and a stubbed assistant, when the script runs, then it writes one row per question with answer, SQL, tables, row count and seconds.
   - verify: `make test-eval` passes the run tests.
3. Given held-back questions in the file, when run without `--include-held-back`, then they are not sent to the assistant.
   - verify: `make test-eval` passes the held-back test.
4. Given a finished run, when the sheet is written, then it has empty score and comment columns for SMEs and a run ID, model ID and prompt version.
   - verify: `make test-eval` passes the sheet-format test.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-21 | A | Question set | Sandbox question set written by CapNexus |

## Evidence

Run sheets in `user-stories/evidence/F09/eval/`.

## Status log

- 2026-12-05: created
