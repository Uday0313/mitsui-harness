---
id: F13-S01
feature: F13
title: Build the acceptance matrix and evidence pack
tier: integrate
executor: mixed
owner: Mike
repo: planning
status: blocked
sow: D9
due: 2026-12-18
blocked_by: [DEP-23]
depends_on_stories: [F01-S01]
params: []                  # proposed: acceptance_matrix_file
human_gates: [Noah Jackson names a Mitsui verifier for each criterion, Noah Jackson receives the evidence pack]
---

## Story

As Mike (engagement manager), I want one acceptance matrix that maps every item 9.4 criterion to its evidence, verifier and result, so that Mitsui can sign off or reject each criterion in writing within the review period.

## Context

Task list Week 5, Fri Dec 18 (evidence pack sent) and Week 6, Mon Dec 21 (verifiers confirmed). The skeleton can be built now from the feature-level criteria of F1 to F14. Filling it needs each feature's evidence and a named Mitsui verifier per row (DEP-23). The unattended-load evidence follows on Dec 24 and after the holiday (F04-S13).

## Acceptance criteria

1. Given the feature files F1 to F14, when the matrix is generated, then every feature-level criterion has one row with feature, criterion, evidence path, verifier and result columns.
   - verify: `scripts/check-acceptance-matrix.sh` exits 0 and reports no feature criterion missing from the matrix. Script created by this story.
2. Given the matrix, when each row is reviewed, then every row names a Mitsui verifier.
   - gate: Noah Jackson confirms the verifier per row by Dec 21 (DEP-23).
3. Given the evidence collected by Dec 18, when the pack is assembled, then every row except the unattended-load rows links to existing evidence or a written rejection reason.
   - verify: `scripts/check-acceptance-matrix.sh --evidence` exits 0 (every linked path exists).
4. Given the pack, when sent, then Noah Jackson has received it by Dec 18 and the send date is recorded.
   - gate: Mike records the send date in the RAID log.
5. Given the F04-S13 export on Dec 24 and the Dec 25 check, when they arrive, then the unattended-load rows link to them.
   - gate: Mike updates the matrix after the next business day.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-23 | C | Acceptance owner and a verifier per criterion | Verifier column left blank and flagged |
| DEP-12 | A | Load window for the unattended-load rows | Row marked "evidence follows Dec 24" |

## Evidence

`user-stories/evidence/F13/acceptance-matrix.md` and the pack index `user-stories/evidence/F13/evidence-pack-index.md`.

## Status log

- 2026-12-05: created
