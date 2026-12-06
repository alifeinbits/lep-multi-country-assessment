# LEP platform architecture

Westeros, Essos, and Ulthos share one Django application and database. Country membership determines which rows a user can read and which countries they can write to. Headquarters uses an explicit LEP Administrators group to read consolidated data. Browser dashboards and APIs call the same authorization and reporting code.

```mermaid
flowchart LR
    HQ["LEP headquarters"] -->|"HTTPS + session"| Web["Bootstrap dashboards"]
    Staff["Country teams"] -->|"HTTPS + session"| Web
    Clients["Country and headquarters API clients"] -->|"HTTPS + token"| API["Django REST Framework v1"]
    Web --> Scope["Country access policy"]
    API --> Scope
    Web --> Stats["Shared reporting queries"]
    API --> Stats
    Scope --> Stats
    Scope -->|"Scoped lists and authorized writes"| DB[("PostgreSQL")]
    Stats -->|"Grouped counts within scope"| DB
    API -->|"Per-user request rates"| Cache[("Django cache or shared Redis")]
    Ops["Trusted provisioning administrators"] -->|"Django Admin"| DB
```

## Country isolation and workflows

Django authenticates the user first. The application then starts each tenant query from that user’s allowed countries. The country detail and dashboard routes use scoped lookups. Record filters narrow an already-scoped queryset. Record creation checks the administrator assignment for the submitted country before calculating the record’s initial status or attempting the insert. The user directory reads only membership rows for countries the caller administers, with an explicit cross-country read for LEP administrators.

The country ID on the record is the data ownership boundary. Headquarters totals sum the grouped database counts for each accessible country. The current model treats one operational record as one beneficiary within a country. A reference may recur in another country, so the central number sums country registrations. It cannot establish whether the same person registered in multiple countries.

The first country-specific setting controls whether new registrations start in `pending_review`. Essos enables review in the demo. Changing the setting affects new registrations and preserves existing statuses. A new country can be added with configuration and memberships using the existing application and API.

## Entity relationships

```mermaid
erDiagram
    AUTH_USER ||--o{ COUNTRY_MEMBERSHIP : holds
    COUNTRY ||--o{ COUNTRY_MEMBERSHIP : grants
    COUNTRY ||--o{ OPERATIONAL_RECORD : owns
    AUTH_USER }o--o{ AUTH_GROUP : joins
    AUTH_USER ||--o| API_TOKEN : authenticates_with

    COUNTRY {
        bigint id PK
        string code UK
        string name
        boolean requires_registration_review
    }
    COUNTRY_MEMBERSHIP {
        bigint id PK
        bigint user_id FK
        bigint country_id FK
        string role
    }
    OPERATIONAL_RECORD {
        bigint id PK
        bigint country_id FK
        string beneficiary_reference
        string district
        string program
        string status
        date registration_date
    }
```

- `CountryMembership` uniquely constrains `(user_id, country_id)`. The `(country_id, role)` index supports assignment and directory lookups.
- `OperationalRecord` uniquely constrains `(country_id, beneficiary_reference)`. The database enforces valid membership roles and record statuses. Deleting a country is protected while it has memberships or records.
- Record indexes cover `(country_id, registration_date)` and `(country_id, status, registration_date)` for the common country and date queries. District and program are strings in the prototype. Promote them to reference data if the organization needs centralized catalog management or consistent cross-country reporting labels.

## Proposed deployment

Deploy one stateless Django service behind HTTPS, with a managed PostgreSQL database and a shared Redis cache. Serve static files through the deployment's web tier. Restrict access to the provisioning admin and supply credentials through a secret store. Use a separate migration identity and run migrations once per release. Exercise migrations in staging, use additive schema changes for phased rollouts, and retain backups with restoration drills.

Before onboarding each country, confirm connectivity, uptime expectations, data residency, and what information headquarters may see. If residency requires local storage, deploy the same code in the required region and publish only approved aggregate statistics to headquarters through an authenticated service integration. Track request errors, write failures, throttling, backups, and aggregate freshness if reporting becomes asynchronous. Avoid logging authorization headers or beneficiary payloads.
