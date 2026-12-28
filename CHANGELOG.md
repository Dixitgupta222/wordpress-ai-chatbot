# Changelog

Changes to project direction and planning documentation are recorded here. This is not an application release history.

## Unreleased

- Replaced the prior unspecified hosting direction with the approved independent client-hosted architecture: separate WordPress/MySQL or MariaDB, FastAPI, PostgreSQL/pgvector, and OpenAI account/API key for each client.
- Recorded that each client manages and pays their backend hosting, database hosting, infrastructure, and OpenAI usage.
- Clarified product responsibilities: maintain the reusable plugin, provide the FastAPI backend application, and provide database setup, deployment, and installation documentation.
- Removed central FastAPI hosting, shared central PostgreSQL, central owner-paid OpenAI billing, and the central platform-owner dashboard from MVP scope.
- Preserved the client WordPress admin dashboard, lead management, and AI usage-monitoring requirements.
- Marked conversation-history persistence as deferred from MVP.
- Marked deployment and credential-management details as pending; Docker Compose is only a possible proposal.
