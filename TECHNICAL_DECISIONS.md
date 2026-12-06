# Technical decisions and reflection

## 1. How would you deploy and maintain it across the three countries?

Start with one managed PostgreSQL database, a shared Redis cache, and a stateless Django service behind an HTTPS reverse proxy. A single schema and release process keeps the prototype easy to install and makes consolidated reporting an ordinary database query. Separate schemas or databases would strengthen infrastructure isolation but require tenant routing, separate migration coordination, and a way to aggregate across stores.

Confirm hosting and data transfer requirements with each country before collecting real records. If a country requires separate storage, use the same application release in that region and sync only approved aggregate metrics through a separately authenticated integration. Schedule maintenance with country teams, check migrations in staging, and test backups by restoring them. Monitor error and latency rates and failed migrations at every release.

## 2. How would you handle a substantially different workflow?

Keep small differences in typed country settings. Essos requires review when a registration is submitted, which changes its initial status without changing the API. If a country introduces several stages, define explicit transition rules in a workflow module selected by country configuration. Add tests for the permitted actions and state changes in each workflow. Keep records tenant-scoped throughout and retain shared reporting fields so headquarters can compare countries. Add separate workflow-specific data models when new fields and constraints justify them.

## 3. What are the biggest risks?

- **Shared-database isolation.** A future view could bypass the scoped query helpers. Review new entry points, test cross-country behavior, and keep Django Admin provisioning restricted. Evaluate PostgreSQL row-level security for defense in depth, including a clear policy for headquarters and migration connections.
- **Credential lifetime and request limits.** DRF tokens require operator rotation. The prototype's throttle counters are approximate and local by default. Deploy Redis for a common counter cache plus reverse-proxy limits for request volume and login abuse. Consider revocable, short-lived credentials for production clients.
- **Reporting semantics.** A reference is unique within each country. Headquarters sums registrations and cannot deduplicate people across countries. Agree on metric definitions and permitted data sharing before making the totals operational.
- **Operational workflow coverage.** The review flag demonstrates the initial state. Completing a review and changing assignments require additional product decisions and permissions. Trusted provisioning staff manage accounts and memberships in the prototype.

## 4. What would you improve with another week?

First, test row-level security on PostgreSQL and add a CI job that runs the tenant suite and verifies migrations against it. Next, add an auditable review transition and trace membership changes. Benchmark aggregate queries and request limits with representative data before investing in cached reporting. Agree on token lifetime, rotation, and service identities before connecting outside clients.

## AI assistance

Codex assisted with the initial design and drafted substantial parts of the Django models, migrations, provisioning and seed code, tenant policy, dashboards, API, tests, and documentation. This includes the diagrams and the reflection draft. The reported verification comes from executed tests and a PostgreSQL smoke test. The candidate is responsible for reviewing and explaining the authorization boundaries, workflow rule, database constraints, and deployment trade-offs before submission.
