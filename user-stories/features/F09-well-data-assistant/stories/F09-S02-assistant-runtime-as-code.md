---
id: F09-S02
feature: F9
title: Build the assistant on AgentCore Runtime as code
tier: build
executor: agent
owner: Soma
repo: project-mep-AWS-Code
status: ready
sow: D6
due: 2026-12-07
blocked_by: []
depends_on_stories: [F08-S01, F08-S03, F09-S01]
params: [bedrock_model_id, aws_home_region, timeout_question_s]
human_gates: []
---

## Story

As Soma (solution architect), I want the assistant packaged and deployed to AgentCore Runtime from the Code repository, so that it can call the Gateway tools and answer questions with Claude on Bedrock.

## Context

Task list Week 4, Mon Dec 7. The agent runs on AgentCore Runtime, uses `bedrock_model_id` (default `us.anthropic.claude-opus-5-5`; `us.anthropic.claude-sonnet-5-5` for comparison) and connects to the Gateway as an MCP client. A question has an end-to-end time limit of `timeout_question_s`. Unit tests use a stubbed model client because live Bedrock calls are blocked by RAID I-17. Out of scope: user token handling (F09-S03), Guardrails (F09-S04), the POC deployment (F09-S06).

## Acceptance criteria

1. Given the assistant stack, when synthesized, then it has an AgentCore Runtime with the model ID from `bedrock_model_id`, a US inference profile only, and permissions only for that model and the Gateway.
   - verify: `make test-assistant` passes the synth assertions.
2. Given `bedrock_model_id` set to the Sonnet 5.5 profile, when synthesized, then only the model changes.
   - verify: `make test-assistant` passes the model-switch test.
3. Given a stubbed model and a stubbed Gateway, when a question runs, then the agent lists tools, calls them in order and returns the formatted answer from F09-S01.
   - verify: `make test-assistant` passes the agent-loop tests.
4. Given a question that runs longer than `timeout_question_s`, when the limit is reached, then the agent stops and returns a timeout message.
   - verify: `make test-assistant` passes the timeout test.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-06 | A+D | AgentCore Runtime and model in us-east-1 | Stubbed model client in tests |

## Evidence

Test output.

## Status log

- 2026-12-05: created
