---
id: F12-S03
feature: F12
title: Build the latency, error and throttling dashboard with GenAI observability traces
tier: build
executor: agent
owner: Venkat
repo: project-mep-AWS-Code
status: ready
sow: D8
due: 2026-12-09
blocked_by: []
depends_on_stories: [F12-S01]
params: [timeout_question_s, aws_home_region]
human_gates: []
---

## Story

As the Mitsui pilot lead, I want one dashboard that shows answer latency, errors, Bedrock throttling and the assistant's traces, so that I can confirm the 60-second target and see how answers are reached.

## Context

Task list Week 4, Wed Dec 9: latency, error and throttling dashboards. The scope call (`knowledge/project-scope-11232026.md`) asks to show traces and the CloudWatch GenAI observability dashboard so Mitsui can see how decisions happen. The latency report feeds F10 criterion 5 and F13-S07.

## Acceptance criteria

1. Given the dashboard as code, when synthesized, then it has widgets for p50 and p90 question latency, error count by component, and Bedrock throttling count.
   - verify: `make test-dashboard` passes (synth assertions). Target created by this story.
2. Given the dashboard, when opened, then it links to AgentCore Observability traces and the CloudWatch GenAI observability view for the assistant.
   - verify: `make test-dashboard` asserts the links.
3. Given sandbox traffic of at least 20 questions, when the latency report script runs, then it prints median and p90 latency in seconds and marks PASS when p90 is under 60 seconds.
   - verify: `scripts/latency-report.sh --env sandbox` exits 0 and writes a report. Script created by this story.
4. Given a trace for one question, when opened from the dashboard, then it shows each tool call and its SQL in order.
   - verify: `scripts/test-dashboard.sh --env sandbox --case trace` exits 0.

## Dependencies

| ID | Type | What the story needs | Placeholder used until resolved |
|---|---|---|---|
| DEP-06 | A+D | AgentCore Observability in us-east-1 | Sandbox in us-east-1 |

## Evidence

Dashboard export and latency report in `user-stories/evidence/F12/`.

## Status log

- 2026-12-05: created
