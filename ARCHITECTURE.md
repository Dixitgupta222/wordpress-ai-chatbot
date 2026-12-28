# Architecture

## Status and scope

The client-hosted, independent-infrastructure architecture is approved. This document records approved boundaries and requirements separately from proposed workflows. It does not define finalized schemas, API endpoints, deployment procedures, or credential-management methods.

## Approved topology

Each client operates a separate environment consisting of:

1. Their own WordPress installation and MySQL/MariaDB database.
2. A separate Python/FastAPI backend instance.
3. A separate PostgreSQL database with pgvector.
4. Their own OpenAI account and API key.
5. Their own hosting and infrastructure, including backend and database hosting and OpenAI API usage expenses.

The client manages and pays for the backend hosting, database hosting, and OpenAI usage. Centralized FastAPI hosting, shared central PostgreSQL infrastructure, central owner-paid OpenAI billing, and a central platform-owner dashboard are removed from MVP scope. The client WordPress admin dashboard remains in scope.

## Product responsibilities

The product team will develop and maintain the reusable WordPress plugin, provide the FastAPI backend application, and provide database setup instructions plus deployment and installation documentation. This does not imply that the product team hosts or operates each client's backend or databases.

## Initial compatibility targets

The approved initial targets are WordPress 6.5+, PHP 8.1+, MySQL 8.0+, MariaDB 10.6+, and HTTPS-enabled websites. These are planning targets; actual compatibility must be validated during implementation and testing.

## Database responsibilities

### Client WordPress MySQL/MariaDB

- Plugin settings
- Customer leads and lead management
- Existing WordPress content and user information
- AI usage monitoring dashboard data is a requirement; the metric source, storage location, and data model are pending

### Client PostgreSQL with pgvector

- Website identifiers within that client's independent environment
- Knowledge documents
- Knowledge chunks
- Embeddings
- AI retrieval metadata
- Conversation history persistence is deferred from MVP; the earlier database-responsibility listing does not make it an MVP feature

These are responsibility areas, not table definitions. Schema, identifiers, indexes, relationships, consistency, retention, deletion, and usage-metric ownership remain to be designed.

## Proposed RAG workflow

1. Content for a client site is selected for ingestion.
2. That client's FastAPI backend processes the content into document and chunk representations.
3. Embeddings are generated using the client's configured OpenAI account and stored in that client's PostgreSQL/pgvector database.
4. A chat request is associated with the client's own installation and backend.
5. The backend retrieves relevant knowledge from that client's database and uses the context for AI processing with that client's OpenAI credentials.

This workflow is proposed and does not finalize ingestion initiation, supported sources, parsing, chunking, embedding model, retrieval parameters, prompts, citations, freshness, or failure behavior. Credential provisioning and secure storage remain pending.

## Leads and AI usage monitoring

Lead management and AI usage monitoring are retained requirements for the client WordPress admin dashboard. Leads are managed in the client's WordPress database. The meaning of usage metrics, their source, refresh behavior, storage, presentation, and relationship to OpenAI billing remain unresolved. The metrics must be considered in the context of each client's own backend and OpenAI account. No central platform-owner dashboard is in MVP scope.

## Conversation history

Conversation-history persistence is deferred from MVP. Whether it is needed later, what data would be stored, where it would be stored, and retention/deletion behavior remain open decisions. Do not infer that conversation persistence is part of the initial release from earlier database-responsibility wording.

## Deployment and credentials

Per-client independent hosting is approved. Specific supported hosting targets, deployment steps, environments, updates, monitoring, backup responsibilities, and operational support boundaries remain pending. Docker Compose may be evaluated and documented as a proposed deployment option; it is not an approved requirement.

Each client must configure their own OpenAI credentials. The configuration flow, storage mechanism, access controls, rotation, and whether the plugin or backend accepts or stores the key remain pending. Do not put credentials in examples or documentation in a way that suggests a finalized mechanism.

## Security and privacy requirements

Future designs must cover per-client isolation, authentication and authorization between the plugin and its backend, secure credential handling, TLS, input validation, abuse controls, prompt/content-injection risks, privacy and consent, retention and deletion, safe logging, backup protection, and WordPress capability and output-safety practices. These are requirements to address, not claims that controls are implemented.

## Open architecture topics

See [DECISIONS.md](DECISIONS.md) for unresolved decisions and [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for API planning. Deployment and credential-management details remain pending.
