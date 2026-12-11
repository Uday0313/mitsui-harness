# F04-S07: pending items after the done record

Story F04-S07 is recorded as done on the basis of the merged code (project-mep-AWS-Code PR #13, merge commit `63371a8`, contained in the pinned `3592bcd`) and the story's AC1 update (planning PR #51).
Nothing below has been run against AWS or the sandbox, and the agent did not do any of it. Each item is for the named person. Approver, date and result are left blank.

The 2026-12-10 status-log entry in the story set `status` back to ready until these items were recorded. Setting done now was a decision of the story owner and leaves them open.

| # | Pending item | Owner | What to record | Result / date |
|---|---|---|---|---|
| 1 | Baseline KMS key policy: grant `cloudwatch.amazonaws.com` and `events.amazonaws.com` use of `/mep/baseline/kms/key-arn`. This is an Infrastructure story and PR, not a Code change | Venkat | Infrastructure PR link and merge commit | ____ |
| 2 | EventBridge validation: the DMS failure rule pattern (`Failure` category) checked against a real sandbox DMS failure event | Venkat | Captured event JSON and rule match, under `evidence/F04-S07/` | ____ |
| 3 | Sandbox test (AC3): deploy through the pipeline, then `make test-alarm` publishes `LoadSucceeded = 0`; the partial-load alarm goes to ALARM | Venkat | Evidence JSON under `evidence/F04-S07/`; the subscription address is the CapNexus on-call address, not the Mitsui list | ____ |
| 4 | Email sign-off: receipt of the test alarm email at the on-call address, with screenshot | Venkat (PR author) | Screenshot path under `evidence/F04-S07/`, sign-off name and date | ____ |

## Not covered by this record

Deployment (a person, through the pipeline), the F04-S12 fault test, and any email to the Mitsui distribution list (AWSMEP-Management@mitsui-ep.com).
