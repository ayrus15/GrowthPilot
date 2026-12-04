# Worker contract

Production deployments run a separate worker process connected to `REDIS_URL`. It consumes queued audit identifiers, marks each run `running`, applies bounded retries with exponential backoff, and persists a terminal `completed` or `failed` state. Set `RUN_AUDITS_INLINE=false` for this mode, then run `python -m app.workers.audit_worker`. The Compose configuration starts this worker separately.

Do not execute an external action from a worker without a current task approval and idempotency key.
