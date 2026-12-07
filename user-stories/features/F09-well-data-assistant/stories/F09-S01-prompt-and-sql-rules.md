---
id: F09-S01
feature: F9
title: Write the assistant prompt and SQL rules
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D6
due: 2026-12-07
blocked_by: []
depends_on_stories: [F08-S01]
params: [crosswalk_rules, limit_run_select_rows, sme_descriptions_file]
human_gates: []
---

## Story

As Soma (solution architect), I want a versioned system prompt and SQL rules for the assistant, so that it discovers the schema, joins through the crosswalk, stays within limits and refuses writes in a repeatable way.

## Context

Task list Week 4, Mon Dec 7 (prompt design). Workflow steps Q2 to Q5. The prompt tells the model to: call `list_tables` and `describe_columns` before writing SQL; use `sample_rows` to check values; join MEPWELL, SDEDBPROD and MEPS_ARIES only through the crosswalk in `crosswalk_rules`; write one SELECT per question; answer with a short table plus the SQL that ran; refuse any request to change data. Tool names come from the F08-S01 contract (`run_select`). The join rules use placeholder text until F05-S02 and DEP-13 are done. Out of scope: the runtime itself (F09-S02) and Guardrails (F09-S04).

## Acceptance criteria

1. Given the prompt file, when loaded, then it names exactly the four tools from the tool contract and no others.
   - verify: `make test-assistant` passes the prompt-contract test. Target created by this story.
2. Given the prompt and SQL rules, when rendered with `crosswalk_rules`, then the join hints for each database pair appear in the prompt and a missing rule fails the build.
   - verify: `make test-assistant` passes the crosswalk-render test.
3. Given recorded model turns (fixtures) for a single-database question and a cross-database question, when the answer formatter runs, then the output is a table of at most `limit_run_select_rows` rows followed by the SQL that ran.
   - verify: `make test-assistant` passes the answer-format tests.
4. Given requests to delete, update, insert, drop or create, when the refusal rule runs on the model's planned SQL, then no `run_select` call is made and the answer states the refusal.
   - verify: `make test-assistant` passes the write-refusal tests (at least 6 phrasings).

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-13 | A | Join keys and crosswalk rules | Placeholder `crosswalk_rules` from the sandbox schema |
| DEP-17 | A | SME descriptions | Descriptions loaded so far, placeholder text for the rest |
| DEP-21 | A | Example questions | Sandbox questions written by CapNexus |

## Evidence

Test output. Prompt version recorded in `user-stories/evidence/F09/prompt-version.txt` when F09-S06 deploys it.

## Status log

- 2026-12-05: created
