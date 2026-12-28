# API Documentation and Planning

## Status

No API endpoints, payloads, authentication mechanisms, or error contracts are finalized. This document is a planning placeholder, not an implementation contract.

## Approved deployment context

Each client runs a separate FastAPI backend instance alongside their own WordPress site and PostgreSQL/pgvector database. The WordPress plugin communicates with that client's backend. Each client configures their own OpenAI account and API key for their backend. There is no central API service or shared platform database in the approved architecture.

The credential configuration and storage mechanism, network topology, supported hosting targets, and plugin/backend authentication remain pending.

## Contract topics to resolve

- Per-client backend base URL and environment configuration
- Site/installation identity and plugin-to-backend authentication
- Client OpenAI credential configuration and how the backend accesses credentials
- Chat request/response semantics and streaming, if any
- Knowledge ingestion and lifecycle operations
- Lead capture flow and whether lead data traverses the backend
- AI usage data source and how usage information reaches the client WordPress admin dashboard
- Request validation, response formats, error taxonomy, and retry behavior
- API versioning, compatibility, timeouts, and rate limits
- Logging, tracing, and privacy-safe operational metadata

## Documentation rule

When contracts are approved, document each operation with its purpose, authorization, request and response shape, validation, errors, limits, and privacy implications. Until then, do not invent endpoint names or schemas in this document or related planning material.
