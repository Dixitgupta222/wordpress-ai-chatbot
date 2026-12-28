# Project Requirements

This document records approved MVP requirements, deferred scope, and unresolved details. It does not define implementation, database schemas, or API endpoints.

## Approved

### Product and client infrastructure

- Provide and maintain a reusable WordPress AI Chatbot plugin.
- Provide the Python/FastAPI backend application, database setup instructions, and deployment and installation documentation.
- Each client owns and pays for their separate WordPress installation and MySQL/MariaDB database, FastAPI backend instance, PostgreSQL database with pgvector, hosting/infrastructure, and OpenAI usage.
- Each client configures and uses their own OpenAI account and API key.
- Leads are stored in the client's WordPress database.
- The client WordPress admin dashboard is in scope. A centralized backend, shared central database, central OpenAI billing, and platform-owner dashboard are not in MVP scope.
- Keep this project independent of the previous AI Lead Analyzer project.

### Chatbot behavior and languages

- Use a professional but friendly tone and concise responses.
- Do not make unsupported claims.
- Automatically detect English or Hindi and respond in the visitor's language.
- Support temporary active-session conversational context. This does not mean persistent conversation history is stored.

### Knowledge sources and synchronization

- Support these four knowledge sources:
  1. Published WordPress pages.
  2. Published WordPress blog posts.
  3. Manually added FAQs.
  4. Manually added business information, including services, pricing, and contact details.
- Automatically synchronize new and updated published WordPress content.
- Remove unpublished or deleted content from active knowledge.
- Provide a manual **Sync Now** option.

### Grounded answers and source references

- Ground answers in the client's knowledge and do not invent business facts.
- When evidence is insufficient, explain that and offer a contact or lead-capture alternative.
- Show relevant source links when available.

### Lead capture and management

- Support progressive collection of name, email, optional phone, business type, project requirements, optional budget, and consent to be contacted.
- Save a concise AI-generated project/enquiry summary with each lead. Do not store the entire conversation as a substitute for the summary.
- Email lead notifications to the website administrator through the WordPress site's configured email system. Provide an enable/disable setting.
- Provide a dedicated WordPress admin section for lead management, including individual lead details.
- Support these lead statuses: **New**, **Contacted**, **Converted**, and **Closed**.
- Support CSV export of all leads and, where practical, selected leads. Include lead details, requirements, AI summary, status, and submission date.

### Usage monitoring and spam protection

- Support per-client configurable monthly AI message limits.
- Show an AI usage counter in the WordPress admin dashboard, provide near-limit warnings, and gracefully restrict usage at the configured limit.
- Provide server-side rate limiting, basic spam detection, input validation, optional CAPTCHA integration, and duplicate-submission protection.

### Failure handling

- Show friendly errors when backend or related operations fail.
- Keep the WordPress site functional during backend failures.
- Do not lose leads that have already been submitted.
- Offer a contact alternative where available.
- Support safe retries without creating duplicate leads.

### Appearance and display controls

- Allow configuration of primary color, bottom-right or bottom-left position, chatbot name, welcome message, launcher icon, and light/dark mode.
- Show the chatbot on all public pages by default, with options to exclude pages or select specific pages.

### Accessibility and responsiveness

- Support mobile, tablet, and desktop layouts.
- Support keyboard operation, screen-reader labels, visible focus, sufficient contrast, and accessible validation and error messages.

### Setup wizard

- Provide a guided setup wizard covering plugin installation and activation, FastAPI connection, website identity/authentication configuration, connection test, chatbot configuration, and enablement.

### Compatibility and testing

- Initial compatibility targets are WordPress 6.5+, PHP 8.1+, MySQL 8.0+, MariaDB 10.6+, and HTTPS-enabled websites. Actual compatibility must be validated during implementation and testing.
- Testing requirements include pytest, PHPUnit, WordPress-to-FastAPI integration testing, security testing, installation testing, end-to-end testing, responsive testing, and failure scenarios.

## Deferred

- Persistent conversation-history storage is deferred from MVP. Temporary active-session conversational context remains supported.
- Do not store the entire conversation as a substitute for the required concise AI-generated lead summary.

## Unresolved

These details remain open. Do not infer technical decisions from the requirements above:

- The exact AI usage metric: messages, tokens, or both.
- Database schemas, API endpoints, payloads, and other technical implementation details.
- Exact technical implementation of website identity/authentication configuration and the setup wizard.
- Credential provisioning and secure storage details for each client's OpenAI API key.
- Deployment targets and procedures, operational responsibilities, and whether Docker Compose is suitable as an optional documented deployment path.
- Exact data retention and deletion policies, including any future reconsideration of persistent conversation history.
- Detailed behavior for integration boundaries, retries, failure states, and validation/test acceptance criteria where not explicitly specified above.
