from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ExecutionLog, Task


class WorkflowError(ValueError):
    pass


TRANSITIONS = {
    "draft": {"pending_review", "rejected"},
    "pending_review": {"approved", "rejected", "revision_requested"},
    "revision_requested": {"pending_review"},
    "approved": {"executed"},
    "rejected": set(),
    "executed": set(),
}


def transition_task(task: Task, next_status: str) -> Task:
    if next_status not in TRANSITIONS.get(task.status, set()):
        raise WorkflowError(f"Cannot transition task from {task.status} to {next_status}.")
    task.status = next_status
    return task


def revise_task(task: Task, output: dict) -> Task:
    if task.status not in {"draft", "revision_requested"}:
        raise WorkflowError("Only draft or revision-requested tasks can be revised.")
    task.output = output
    # SQLAlchemy applies column defaults on insert, so a newly constructed
    # task can legitimately have no in-memory version yet.
    task.output_version = (task.output_version or 1) + 1
    task.approval_version = None
    task.status = "pending_review"
    return task


def execute_safe_action(db: Session, task: Task, action: str, idempotency_key: str) -> ExecutionLog:
    existing = db.scalar(select(ExecutionLog).where(ExecutionLog.idempotency_key == idempotency_key))
    if existing:
        return existing
    if task.status != "approved" or task.approval_version != task.output_version:
        raise WorkflowError("This task requires a current approval before execution.")
    result = {"action": action, "task_output_version": task.output_version, "external_side_effect": False}
    log = ExecutionLog(task_id=task.id, idempotency_key=idempotency_key, action=action, status="completed", result=result)
    transition_task(task, "executed")
    db.add(log)
    return log
