# F04-S05 Athena target-table DROP

The loader selects the target catalog and database through Athena's `QueryExecutionContext.Catalog` and `QueryExecutionContext.Database`. In the `DROP TABLE` statement, it uses the unqualified target table name enclosed in backticks. [Code PR #12](https://mepusa.ghe.com/MEPUSA/project-mep-AWS-Code/pull/12)

A quoted three-part name such as `"s3tablescatalog/mep-wda-tables"."wda"."wellhub"` fails in Athena DDL like `DROP TABLE`, so the catalog and database must come from the query context. Verified in the CapNexus sandbox with query `cc3167fa`.

## Pending sandbox check

Confirm the Athena workgroup result-encryption setting and the staging bucket encryption configuration, then retry writes to `wda_meta.name_map` and record the outcome.
