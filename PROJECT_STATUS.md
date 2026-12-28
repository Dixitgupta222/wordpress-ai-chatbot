# Project Status

## Current phase

**Phase 1 — Requirements and Architecture**

## Project objective

Develop and maintain a reusable WordPress AI Chatbot plugin, provide its FastAPI backend application, and provide database setup, deployment, and installation documentation. Each client runs and pays for an independent environment.

## Environment

- Cursor connected
- Codex connected
- GitHub repository connected
- Local workspace verified

## Approved architecture status

- Each client has their own WordPress installation and MySQL/MariaDB database.
- Each client has a separate FastAPI backend instance and PostgreSQL database with pgvector.
- Each client configures and pays for their own OpenAI account/API usage.
- Each client manages and pays for their backend and database hosting and infrastructure.
- No centralized FastAPI hosting, shared central PostgreSQL, central owner-paid OpenAI billing, or central platform-owner dashboard is in MVP scope.
- Client WordPress admin dashboard, lead management, and AI usage monitoring remain requirements.
- Conversation-history persistence is deferred from MVP.
- Approved initial compatibility targets: WordPress 6.5+, PHP 8.1+, MySQL 8.0+, MariaDB 10.6+, and HTTPS-enabled websites. Actual compatibility must be validated during implementation and testing.
- Detailed schemas, API contracts, deployment details, and credential-management methods remain pending.

## Progress

This workspace previously contained planning documents only. This update records the approved infrastructure change in documentation. No application code, database migrations, or dependencies are part of this work.

## Pending before implementation

- Complete and review functional and non-functional requirements in [REQUIREMENTS.md](REQUIREMENTS.md).
- Resolve deployment, credential-management, authentication, and usage-monitoring details recorded in [DECISIONS.md](DECISIONS.md).
- Define and approve schemas and database lifecycle responsibilities.
- Define and approve plugin/backend API contracts.
- Document database setup, deployment, and installation procedures after the deployment decisions are settled.
- Review privacy, consent, and security requirements and explicitly transition out of Phase 1.

## Independence

This project is independent of the previous AI Lead Analyzer project. Do not reuse its code, schema, configuration, or assumptions without a separately documented and approved decision.
