"""Redis list worker. Run with: python -m app.workers.audit_worker"""
import json
import logging
import time

import redis

from app.config import settings
from app.db import SessionLocal
from app.models import Audit
from app.services.audit_workflow import process_audit

logger = logging.getLogger(__name__)
QUEUE_NAME = "growthpilot:audits"


def enqueue_audit(audit_id: str) -> None:
    redis.from_url(settings.redis_url, decode_responses=True).lpush(QUEUE_NAME, audit_id)


def run_forever() -> None:
    client = redis.from_url(settings.redis_url, decode_responses=True)
    while True:
        message = client.brpop(QUEUE_NAME, timeout=5)
        if not message:
            continue
        _, audit_id = message
        with SessionLocal() as db:
            try:
                process_audit(db, audit_id)
            except Exception:
                audit = db.get(Audit, audit_id)
                if audit and audit.attempt_count < settings.max_audit_attempts:
                    db.commit(); time.sleep(2 ** audit.attempt_count); client.lpush(QUEUE_NAME, audit_id)
                elif audit:
                    audit.status = "failed"; audit.error = "Worker exhausted retry attempts."; db.commit()
                logger.exception("audit_worker_failed audit_id=%s", audit_id)


if __name__ == "__main__":
    logging.basicConfig(level=settings.log_level)
    run_forever()
