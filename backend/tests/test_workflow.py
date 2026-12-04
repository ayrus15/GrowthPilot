import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Task
from app.services.workflow import WorkflowError, execute_safe_action, revise_task, transition_task


def task(status: str = "draft") -> Task:
    return Task(id="task-1", business_id="business-1", title="Improve metadata", status=status, output={})


def test_task_state_machine_rejects_invalid_transition():
    with pytest.raises(WorkflowError):
        transition_task(task("draft"), "executed")


def test_revision_invalidates_earlier_approval():
    item = task("revision_requested")
    item.approval_version = 1
    revise_task(item, {"draft": "new output"})
    assert item.status == "pending_review"
    assert item.output_version == 2
    assert item.approval_version is None


def test_safe_execution_is_idempotent():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        item = Task(business_id="business-1", title="Draft", status="approved", output={}, output_version=1, approval_version=1)
        db.add(item); db.commit()
        first = execute_safe_action(db, item, "save_draft", "request-key-123")
        db.commit()
        again = execute_safe_action(db, item, "save_draft", "request-key-123")
        assert first.id == again.id
        assert again.result["external_side_effect"] is False
