# Architecture

Portfolio overview of the final-design implementation.

```mermaid
flowchart TD
  UI[React / TypeScript / Vite] --> API[Django API]
  API --> DB[(PostgreSQL)]
  Admin[Django Admin] --> DB
  UI --> Demo[Cloudflare Worker - separate demo]
  Demo --> D1[(D1)]
```

The full application and public demo are separate environments; accounts and work records are not synchronized. Server-side role checks, transactional capacity enforcement, submission idempotency and version history protect the submission workflow. The demo uses fictional data. The full application supports organization moderation and assigned mentors.

The pilot has not been validated in production. This document describes the team implementation, not code included in this portfolio repository.
