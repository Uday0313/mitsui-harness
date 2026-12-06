---
id: F13-S02
feature: F13
title: Freeze the question set, held-back set and tolerance
tier: integrate
executor: mixed
owner: Mike
repo: planning
status: blocked
sow: D9
due: 2026-12-10
blocked_by: [DEP-21]
depends_on_stories: [F01-S04]
params: [question_set_file]   # proposed: question_tolerance
human_gates: [SMEs sign the frozen question set and expected answers, Noah Jackson agrees the tolerance]
---

## Story

As Mike (engagement manager), I want the question set of about 30 questions frozen with SME-signed expected answers, a held-back subset and an agreed tolerance, so that the 80% criterion is judged against a fixed target.

## Context

Task list Week 4, Thu Dec 10. The Deliverable 1 outline set about 7 questions per database and 9 joins. Expected answers use a snapshot date because data reloads daily (DEP-21 step 3). About 10 questions are held back and never used for tuning (F09, F13-S03).

## Acceptance criteria

1. Given the SME drafts, when the set is frozen, then `question_set_file` holds about 30 questions, each with expected answer, data date, tables used and SME owner.
   - verify: `scripts/check-question-set.sh` exits 0 (every question has the four fields). Script created by this story.
2. Given the frozen set, when the held-back subset is chosen, then about 10 questions are marked held back and the list is stored where the tuning workflow cannot read it.
   - verify: `scripts/check-question-set.sh --held-back` exits 0 and reports 8 to 12 held-back questions.
3. Given the scoring rules, when agreed, then the tolerance for numbers and dates is written into the question set header.
   - gate: Noah Jackson agrees the tolerance in writing.
4. Given the frozen file, when signed, then the SMEs' sign-off and the freeze date are recorded and the file is not changed afterwards.
   - gate: SMEs sign the set on or before Dec 10.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-21 | A | SMEs, questions, expected answers | Deliverable 1 outline questions without expected answers |
| DEP-13 | A | Join rules for the cross-database questions | Draft crosswalk from F05-S02 |

## Evidence

`user-stories/evidence/F13/question-set-freeze.md` (sign-off and freeze date).

## Status log

- 2026-12-05: created
