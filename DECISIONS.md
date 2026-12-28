# Decisions

This register distinguishes owner-approved direction from unresolved details and proposals. Approved architecture does not imply that schemas, APIs, deployment methods, or credential-management flows are finalized.

## Approved decisions

| ID | Decision | Status |
| --- | --- | --- |
| D-001 | Build and maintain a reusable WordPress AI Chatbot plugin for different client websites and provide the FastAPI backend application and setup/deployment/installation documentation. | Approved |
| D-002 | Use WordPress, PHP, JavaScript, HTML/CSS, Python, FastAPI, PostgreSQL/pgvector, OpenAI API, and WordPress MySQL/MariaDB. | Approved |
| D-003 | Each client has their own WordPress installation and MySQL/MariaDB database. | Approved |
| D-004 | Each client has a separate FastAPI backend instance and separate PostgreSQL/pgvector database. No centralized FastAPI hosting or shared central PostgreSQL infrastructure. | Approved |
| D-005 | Each client has and configures their own OpenAI account and API key, and pays for their AI usage. | Approved |
| D-006 | Each client manages and pays their own backend hosting, database hosting, and infrastructure expenses. | Approved |
| D-007 | WordPress MySQL/MariaDB is responsible for plugin settings, customer leads and lead management, and existing WordPress content and user information. | Approved |
| D-008 | The client WordPress admin dashboard, lead management, and AI usage monitoring remain product requirements. | Approved |
| D-009 | A central platform-owner dashboard is excluded from MVP scope. | Approved |
| D-010 | Conversation-history persistence is deferred from MVP. | Approved |
| D-011 | Keep this project independent of the previous AI Lead Analyzer project. | Approved |
| D-012 | Current phase is Phase 1 — Requirements and Architecture; detailed schemas and API contracts remain pending. | Current status |
| D-013 | Initial compatibility targets are WordPress 6.5+, PHP 8.1+, MySQL 8.0+, MariaDB 10.6+, and HTTPS-enabled websites. Actual compatibility must be validated during implementation and testing. | Approved |

## Unresolved decisions

- Supported client hosting targets, deployment procedure, environments, updates, monitoring, backups, support boundaries, and operational responsibilities.
- Whether Docker Compose is suitable as a documented optional deployment path; it is not an approved requirement.
- OpenAI credential configuration flow, secure storage location, access controls, and rotation procedure.
- Site identity and plugin-to-backend authentication within each independent client environment.
- AI usage metrics: definition, data source, storage location, aggregation, dashboard presentation, and relationship to provider billing.
- Database schemas, identifiers, indexes, constraints, data ownership, consistency, retention, and deletion behavior.
- Supported knowledge sources, ingestion authorization, refresh/removal lifecycle, parsing, chunking, embedding model, and retrieval behavior.
- Lead fields, consent, validation, spam controls, deduplication, and lifecycle details.
- API endpoints, payloads, authentication, versioning, error behavior, timeouts, and rate limits.
- Whether conversation history is ever added after MVP and, if so, its data scope, location, retention, and deletion policy.
- Service availability expectations.

## Change process

When an open item is approved, record the outcome, rationale, date, and status here and align related documentation. Do not silently promote a proposal to an approved design.
