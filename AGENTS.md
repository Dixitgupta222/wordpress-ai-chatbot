# Working Rules for Contributors and Coding Agents

## Project stage

The project is in **Phase 1 — Requirements and Architecture**. The approved topology is client-hosted and independently operated per client. Detailed schemas, API contracts, deployment procedures, and credential-management details remain pending. Planning documents do not authorize application implementation.

## Mandatory rules

- Do not write application code, create Python modules or PHP plugin files, install dependencies, or create database migrations while this project remains in planning.
- Do not invent API endpoints or finalize database schemas. Label proposed designs and unresolved details clearly.
- Preserve the approved per-client architecture: each client has its own WordPress/MySQL or MariaDB, FastAPI instance, PostgreSQL/pgvector database, OpenAI account and API key, hosting, and infrastructure expenses.
- Do not introduce centralized FastAPI hosting, shared central PostgreSQL, central owner-paid OpenAI billing, or a central platform-owner dashboard into MVP scope.
- Preserve the client WordPress admin dashboard, lead-management requirement, AI usage-monitoring requirement, and each client's own OpenAI credentials.
- Treat conversation-history persistence as deferred from MVP unless an owner-approved decision changes that status.
- Keep this project independent of the previous AI Lead Analyzer project. Do not copy or assume its code, data model, configuration, or behavior.
- Mark Docker Compose only as a proposed deployment option unless explicitly approved later.
- Do not claim planned security controls or workflows are implemented.
- Do not commit or push to GitHub unless the project owner explicitly asks.

## Documentation alignment

Keep [ARCHITECTURE.md](ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md), and [API_DOCUMENTATION.md](API_DOCUMENTATION.md) aligned. Mark deployment and credential-management choices pending. Update [PROJECT_STATUS.md](PROJECT_STATUS.md), [TASKS.md](TASKS.md), and [CHANGELOG.md](CHANGELOG.md) when decisions or project status change.

Begin implementation only after the owner reviews planning, required decisions are resolved or explicitly scoped, and the project is explicitly moved to an implementation phase.
