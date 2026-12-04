# Architecture

GrowthPilot is a modular FastAPI and Next.js application. The API persists workspace-scoped businesses, audits, page evidence, findings, tasks, agent runs, execution logs, and evaluation runs through SQLAlchemy. Alembic owns production schema changes.

```text
Next.js dashboard -> FastAPI v1 API -> PostgreSQL
                                  -> Redis worker (production)
                                  -> bounded public crawler -> Gemini
```

The audit orchestrator owns audit state. Crawled content is treated as untrusted evidence. Deterministic checks run before any model call. Gemini output is schema-validated and records its model and prompt version. Findings become reviewable tasks; only a current approved output version can enter one of three safe internal actions: save a draft, mark an internal task complete, or export proposed content. No publishing, messaging, advertising, DNS, hosting, or source-code change is implemented.

## Security boundaries

- Only public HTTP(S) URLs on ports 80 and 443 are accepted.
- DNS destinations are checked before each request and redirect.
- Redirects remain on the registered hostname, response bytes are bounded, and a basic robots policy is respected.
- The browser never receives Gemini credentials.
- Actions require current approval and an idempotency key.

## Known production work

Authentication and workspace membership authorization must be added before any production deployment. A complete robots parser, asynchronous Redis worker implementation, rate limiting, authenticated audit APIs, managed-service provisioning, and live-provider monitoring remain operational deployment work.
