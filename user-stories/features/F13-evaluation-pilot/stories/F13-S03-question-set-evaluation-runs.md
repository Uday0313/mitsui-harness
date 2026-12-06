---
id: F13-S03
feature: F13
title: Run the question-set evaluation and keep a tuning log
tier: integrate
executor: mixed
owner: Soma
repo: project-mep-AWS-Code
status: blocked
sow: D9
due: 2026-12-16
blocked_by: [DEP-21]
depends_on_stories: [F09-S05, F09-S06, F13-S02]
params: [question_set_file, bedrock_model_id]   # proposed: question_tolerance
human_gates: [Mitsui SMEs score each answer with the agreed tolerance]
---

## Story

As the CapNexus AI engineer, I want to run the frozen question set through the deployed assistant, record every answer and SQL, and log each tuning change, so that the SMEs can score accuracy against the 80% target.

## Context

Task list Week 5, Mon Dec 14 (first run), Tue Dec 15 (tune), Wed Dec 16 (re-run). Week 6, Mon Dec 21 (SME scoring). Uses the evaluation harness from F09-S05. Tuning changes descriptions, join hints and prompts only, never on held-back questions. From Dec 18 only fixes for failed tests (code freeze, F13-S08).

## Acceptance criteria

1. Given the deployed assistant, when the evaluation runs, then every question in `question_set_file` has a recorded answer, SQL, latency and run date.
   - verify: `make eval ENV=poc` exits 0 and writes a results file with one row per question. Target from F09-S05.
2. Given a tuning change, when it is made, then the tuning log names the change, the questions it targeted and confirms no held-back question was used.
   - verify: `scripts/check-tuning-log.sh` exits 0 (no held-back question ID appears in the log).
3. Given the final run, when the SMEs score it, then each question has a correct or wrong mark under the agreed tolerance, and the score is at least 24 of 30.
   - gate: Mitsui SMEs score each answer on Dec 21.
4. Given a wrong answer, when scored, then it is logged as a defect with severity.
   - verify: every wrong answer in the results has a matching row in the F13-S06 defect log.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-21 | A | Frozen question set and SME scorers | Draft questions, CapNexus pre-scoring only |
| DEP-06 | A+D | Model quota above 0 (RAID I-17) | none |

## Evidence

Results and tuning log in `user-stories/evidence/F13/evaluation/`.

## Status log

- 2026-12-05: created
