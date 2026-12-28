# WordPress AI Chatbot

## Project objective

Build and maintain a reusable WordPress AI Chatbot plugin for installation on different client websites. Provide the FastAPI backend application and documentation for database setup, deployment, and installation. The chatbot will support knowledge-grounded AI responses, lead management, and AI usage monitoring.

This project is in **Phase 1 — Requirements and Architecture**. The client-hosted, independent-infrastructure architecture is approved. Detailed database schemas, API contracts, deployment procedures, and credential-management details remain pending. This project is independent of the previous AI Lead Analyzer project.

## Approved architecture

Each client has and pays for their own:

- WordPress installation and MySQL/MariaDB database
- Separate Python/FastAPI backend instance
- Separate PostgreSQL database with pgvector
- OpenAI account and API key
- Hosting and infrastructure, including backend and database hosting, and OpenAI API usage

The client manages these services and expenses. There is no centralized FastAPI hosting, shared central PostgreSQL infrastructure, central owner-paid OpenAI billing, or central platform-owner dashboard in MVP scope. The client WordPress admin dashboard remains in scope.

The product responsibilities are to develop and maintain the reusable plugin, provide the FastAPI backend application, and provide database setup, deployment, and installation documentation. Deployment and credential-management procedures are not yet finalized.

## Initial compatibility targets

- WordPress 6.5+
- PHP 8.1+
- MySQL 8.0+
- MariaDB 10.6+
- HTTPS is required

These are approved initial targets. Actual compatibility must be validated during implementation and testing.

## Database responsibilities

**Client WordPress MySQL/MariaDB:** plugin settings, customer leads and lead management, and existing WordPress content and user information.

**That client's PostgreSQL with pgvector:** website identifiers, knowledge documents and chunks, embeddings, and AI retrieval metadata. Conversation-history persistence is deferred from the MVP pending the existing decision; it is not a finalized MVP storage requirement.

Exact schemas, data ownership details, AI usage metric storage, retention, and deletion behavior remain pending. See [ARCHITECTURE.md](ARCHITECTURE.md) and [DECISIONS.md](DECISIONS.md).

## Proposed high-level workflows

### RAG and knowledge

Proposed direction: content for one client site is ingested by that client's backend and the resulting knowledge and embeddings are stored in that client's PostgreSQL/pgvector database. The backend uses the client's configured OpenAI account for AI processing. Ingestion sources, triggers, chunking, retrieval, filtering, and lifecycle behavior are unresolved.

### Leads and AI usage monitoring

Lead management and AI usage monitoring are retained product requirements within the client WordPress admin dashboard. Leads belong in the client's WordPress database. How usage is measured, where metrics are stored, what the dashboard displays, and how it relates to client-paid OpenAI usage remain to be designed. No platform-owner dashboard is in MVP scope.

These are planning descriptions, not finalized workflows, schemas, or API contracts.

## Security requirements

Future design must address per-client isolation, authentication and authorization between the plugin and its backend, secure OpenAI credential configuration and storage, input validation, abuse controls, privacy and consent, retention and deletion, secure transport, safe logging, and safe handling of WordPress content. The credential-management method and deployment security controls remain pending.

## Development rules

- Do not begin application development until planning review and an explicit phase transition.
- Do not treat proposals as finalized schemas, endpoints, or deployment procedures.
- Do not install dependencies or create migrations as part of planning.
- Keep this project independent of the previous AI Lead Analyzer project.
- Do not commit or push changes unless explicitly requested.

## Project documents

- [PROJECT_STATUS.md](PROJECT_STATUS.md): phase and progress
- [REQUIREMENTS.md](REQUIREMENTS.md): approved MVP requirements, deferred items, and unresolved details
- [TASKS.md](TASKS.md): planning work
- [ARCHITECTURE.md](ARCHITECTURE.md): approved topology and proposed workflows
- [DECISIONS.md](DECISIONS.md): approved choices and unresolved decisions
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md): API planning status
- [CHANGELOG.md](CHANGELOG.md): documentation and decision history
- [AGENTS.md](AGENTS.md): repository working rules
