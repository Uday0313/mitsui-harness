# Configuration parameters

Every Mitsui-supplied value (dependency types A and B) is a named parameter. Stories list the parameter names they use. The harness builds against the placeholder, and swapping in the real value is a config change, not a code change.

Rules:
- Type B values (secrets) are never stored here. Only the Secrets Manager secret name is.
- `status` is `placeholder` until the real value is received, then `set`.
- Values in "Proposed default" come from Feature List Section 6 and are not yet agreed with Mitsui.

## Values (type A)

| Parameter | Source DEP | Placeholder or proposed default | Status |
|---|---|---|---|
| `aws_home_region` | DEP-06 | `us-east-1` | set |
| `aws_allowed_regions` | DEP-06 | `us-east-1, us-east-2, us-west-2` | set |
| `account_email_log_archive` | DEP-03 | `TBD` | placeholder |
| `account_email_audit` | DEP-03 | `TBD` | placeholder |
| `account_email_poc` | DEP-03 | `TBD` | placeholder |
| `billing_contact_email` | DEP-26 | `IT.Procurement@mitsui-ep.com` | set |
| `budget_monthly_usd` | DEP-26 | `450` | set |
| `repo_home_url` | DEP-25 | `https://MEPUSA.ghe.com/MEPUSA` | set |
| `vpc_cidr` | DEP-07 | `10.201.0.0/23` | set |
| `onprem_cidrs` | DEP-07 | `172.18.0.0/22` (the range the VPN routes; not the DMS egress destination) | set |
| `palo_alto_public_ip` | DEP-07 | `64.125.72.210` | set |
| `palo_alto_routing_type` | DEP-07 | `static` | set |
| `sql_server_cidrs` | DEP-07, DEP-08 | `172.18.1.245/32` (DMS security group egress destination; each entry must lie entirely inside one `onprem_cidrs` entry) | set |
| `sql_server_ports` | DEP-07, DEP-08 | `1433` (TCP ports the DMS security group opens to `sql_server_cidrs`) | set |
| `sql_server_endpoints` | DEP-07, DEP-08 | `172.18.1.245:1433` for MEPWELL, SDEDBPROD and MEPS_ARIES (one instance) | set |
| `approved_table_list` | DEP-10 | `config/approved-tables.yaml` (Appendix E1), empty until signed | placeholder |
| `sdedbprod_mode` | DEP-11 | `undecided` (`compress_state0` or `evw_views`) | placeholder |
| `load_window` | DEP-12 | `01:00-04:00 America/Chicago` (example only) | placeholder |
| `load_blackout_dates` | DEP-04, DEP-12 | `TBD` | placeholder |
| `crosswalk_rules` | DEP-13 | `config/crosswalk.yaml` | placeholder |
| `masked_column` | DEP-16 | `TBD (use a dummy column in the sandbox; demonstration column to be approved by Matt Schiefelbein)` | placeholder |
| `classification_rules` | DEP-16 | `MEPWELL: Internal; SDEDBPROD: Internal; MEPS_ARIES: Internal; no confidential or sensitive data; nothing outside approved_table_list reaches the model` (InfoSec Q6, Q8, 2026-12-03) | set |
| `sme_descriptions_file` | DEP-17 | `config/descriptions.yaml` (Appendix E2) | placeholder |
| `question_set_file` | DEP-21 | `config/questions.yaml` | placeholder |
| `pilot_users` | DEP-22 | `TBD (about 15)` | placeholder |
| `alarm_distribution_list` | DEP-24 | `AWSMEP-Management@mitsui-ep.com` (InfoSec Q9, 2026-12-03) | set |
| `log_reader_principals` | DEP-24 | `TBD (Entra group behind AWSMEP-Management@mitsui-ep.com; InfoSec Q9 requires a named Entra group)` | placeholder |
| `log_retention_bedrock_invocation` | DEP-24 | `until 90 days after POC end, then delete` (InfoSec Q9, 2026-12-03) | set |
| `log_retention_audit` | DEP-24 | `POC plus 1 year after POC end` for CloudTrail, AgentCore Observability and DMS logs (InfoSec Q9, 2026-12-03) | set |
| `claude_desktop_users` | DEP-20 | `Noah Jackson` (others to be added) | placeholder |
| `entra_client_token_lifetime_max` | DEP-15 | `1 hour`, MFA required (InfoSec Q11, 2026-12-03) | set |
| `entra_tenant_id` | DEP-14 | `TBD` | placeholder |
| `entra_issuer_url` | DEP-14 | `TBD (sandbox: any OIDC provider)` | placeholder |
| `wda_api_audience` | DEP-14 | `TBD` | placeholder |
| `entra_groups` | DEP-14 | `sg-wda-users-well, sg-wda-users-geo, sg-wda-users-econ, sg-wda-econ-sensitive, sg-wda-itpmo-tools, sg-wda-admins, sg-wda-capnexus-engineers` | set |
| `identity_mode` | DEP-27 | `group_fallback` (build default, RAID D-18, 2026-12-05); `propagated` behind the switch. F06-S07 confirms after Noah Jackson accepts the fallback | placeholder |
| `test_users` | DEP-14 | `TBD (Entra UPNs for test users A, B, C)` | placeholder |
| `access_matrix_file` | DEP-16 | `config/access-matrix.yaml` (Appendix E3) | placeholder |
| `s3_tables_namespace` | none | `wda` (proposed default) | placeholder |
| `tool_lambda_role_name` | DEP-27 | `wda-tool-lambda` (proposed default; the only principal the `wda-grp-*` trust policies allow, F07-S01 and F08-S02) | placeholder |
| `geometry_lob_max_kb` | DEP-11 | `64` (unvalidated example DMS limited-LOB cap for shape columns; not evidence that source LOBs fit, validate before real loads) | placeholder |
| `bedrock_model_id` | DEP-06 | Claude Opus 5.5 (default) and Claude Sonnet 5.5 (comparison), US cross-Region inference profile only; Claude Fable 5.x not used (InfoSec Q7, 2026-12-03). Exact profile IDs to be recorded once a Converse call succeeds (RAID I-16) | set |
| `codeconnections_connection_arn` | DEP-25 | `TBD (connection to MEPUSA.ghe.com; not used by F02-S09 after RAID D-16; only for the existing F02-S12 Code pipeline, RAID I-12, I-14)` | placeholder |
| `github_oidc_issuer_url` | DEP-25 | `https://token.actions.mepusa.ghe.com` (verified 2026-12-02 from the live discovery document; subject format and IDs in F02-S09) | set |
| `palo_alto_device_model` | DEP-07 | `PA-1410, PAN-OS 11.2.10-h7` | set |
| `palo_alto_bgp_asn` | DEP-07 | `TBD (only if routing is BGP)` | placeholder |
| `vpn_ike_version` | DEP-07 | `ikev2` (InfoSec Q4, 2026-12-03) | set |
| `vpn_ipsec_encryption` | DEP-07 | `AES-256-GCM` (phase 1 and 2; single value) | set |
| `vpn_ipsec_integrity` | DEP-07 | `SHA2-384` (single value) | set |
| `vpn_dh_group` | DEP-07 | `20` (single value) | set |
| `vpn_phase1_lifetime_s` / `vpn_phase2_lifetime_s` | DEP-07 | `28800` / `3600` | set |
| `onprem_dns_servers` | DEP-07 | `TBD (only if SQL Servers are given by name)` | placeholder |
| `endpoint_az_count` | none | `1` (cost estimate; DMS subnets still span 2 AZs) | placeholder |
| `dms_min_capacity_dcu` | none | `2` (offline example per DMS replication config; not an approved live setting) | placeholder |
| `dms_max_capacity_dcu` | none | `8` (offline example per DMS replication config; not an approved live setting; aggregate cost of three configs to be reassessed) | placeholder |
| `staging_retention_days` | none | `30` (offline example for the DMS staging bucket lifecycle; not an approved live setting) | placeholder |
| `dms_source_ssl_mode` | none | `require` (minimum SSL mode for the SQL Server source endpoints, F04-S02; live TLS and certificate validation pending) | set |
| `secrets_manager_endpoint_override` | none | `TBD (Secrets Manager private-endpoint DNS name from F03-S04; offline DNS fixture until then; no baseline SSM parameter defined)` | placeholder |

Notes on values:
- `repo_home_url`: Noah Jackson confirmed on 2026-11-30 that both repositories,
  `project-mep-AWS-Infrastructure` and `project-mep-AWS-Code`, stay on `MEPUSA.ghe.com`.
  The organization path `MEPUSA` comes from the inspected submodule remotes
  (`https://MEPUSA.ghe.com/MEPUSA/project-mep-AWS-*.git`).
- `budget_monthly_usd`: monthly budget amount 450 (USD), Soma's decision on the
  2026-12-01 call. Mitsui's budget approval is still open (DEP-26).
- `vpc_cidr`, `onprem_cidrs`, `palo_alto_public_ip`, `palo_alto_routing_type`,
  `palo_alto_device_model`: confirmed by Matt Schiefelbein on the 2026-12-01 call and
  Teams chat. Still pending: explicit confirmation that the public IP is statically
  assigned. `palo_alto_bgp_asn` does not apply while routing is static.
- `sql_server_endpoints`: Matt confirmed host `172.18.1.245`, with MEPWELL, SDEDBPROD and
  MEPS_ARIES on the same SQL instance in the same data center (2026-12-01 call and Teams
  chat), and TCP port 1433 (email, 2026-12-01). These are confirmed connection inputs.
  Whether 1433 is a fixed-port configuration, and whether the sources are reachable, have
  not been tested (F03-S06, F04-S09).
- `sql_server_cidrs`, `sql_server_ports`: Soma's 2026-12-04 decision (recorded in F03-S05)
  narrows DMS SQL egress to the SQL Server host `172.18.1.245/32` on TCP 1433. The VPN keeps
  routing `onprem_cidrs` (`172.18.0.0/22`). Config validation requires a non-empty list of IPv4
  CIDRs, each entirely inside one `onprem_cidrs` entry, and fails rather than falling back to
  `onprem_cidrs`. The host and port are the same values as `sql_server_endpoints`. They are
  kept separately because the security group needs CIDRs and ports, and a later endpoint change
  must update both. Offline synth only so far: nothing is deployed and reachability is untested.

## Proposed for F9 to F14 (added 2026-12-05, not yet agreed)

Raised in the F9 to F14 feature files' Open points. Not referenced by any story's `params` until agreed.

| Parameter | Source DEP | Placeholder or proposed default | Status |
|---|---|---|---|
| `bedrock_guardrail_id` | none | Created by F09-S04 | proposed |
| `bot_waf_rate_limit` | DEP-05 (InfoSec Q10) | 300 requests per 5 minutes per IP (proposed) | proposed |
| `azure_bot_app_id` | DEP-18, DEP-14 | WDA-TeamsBot app ID from the Entra admin | proposed |
| `teams_pilot_channel` | DEP-19 | Team and channel name from Noah Jackson | proposed |
| `client_rate_limit_per_user` | DEP-20 (InfoSec Q11) | Requests per minute per user at the client entry point (F11-S01) | proposed |
| `pilot_lead` | DEP-22 | Named by Noah Jackson | proposed |
| `question_tolerance` | DEP-21 | Agreed with the SMEs at the freeze (F13-S02) | proposed |
| `acceptance_matrix_file` | DEP-23 | `user-stories/evidence/F13/acceptance-matrix.md` (proposed) | proposed |
| `it_operations_owner` | DEP-28 | Named by Noah Jackson | proposed |
| `readout_attendees` | DEP-28 | Named by Noah Jackson | proposed |
| `post_poc_decision` | DEP-28 | keep, pause or tear down, decided at the readout | proposed |

## Limits (Feature List Section 6)

InfoSec Q7 (2026-12-03) approved Bedrock use on the condition that these limits (Appendix B of the InfoSec review questions) stay in place. Raising any of them needs a new email approval from Matt Schiefelbein (RAID D-17).

| Parameter | Approved value |
|---|---|
| `limit_list_tables_rows` | 200 |
| `limit_describe_columns_rows` | 300 |
| `limit_sample_rows_default` / `_max` | 10 / 50 |
| `limit_run_select_rows` | 1000 |
| `timeout_list_describe_sample_s` | 10 |
| `timeout_run_select_s` | 30 |
| `timeout_question_s` | 55 |
| `athena_scan_cutoff_gb` | 10 |

## Secrets (type B). Names only

| Parameter | Source DEP | Secret name (placeholder) |
|---|---|---|
| `secret_dms_mepwell` | DEP-09 | `wda/dms/mepwell` |
| `secret_dms_sdedbprod` | DEP-09 | `wda/dms/sdedbprod` |
| `secret_dms_meps_aries` | DEP-09 | `wda/dms/meps_aries` |
| `secret_bot_client` | DEP-14 | `wda/bot/client` |
| `secret_wda_clients_id` | DEP-14 | `wda/entra/wda-clients` |
| `crossaccount_role_arn` | DEP-02 | provided by Mitsui, not stored. Temporary role, deleted after Nov 20. |
