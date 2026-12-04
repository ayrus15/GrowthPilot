from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.evaluations.runner import run_evaluations
from app.models import AgentRun, Audit, Business, EvaluationRun, FindingRecord, Task, Workspace
from app.schemas.workflow import BusinessCreate, ExecuteTask, TaskAction, TaskRevision, WorkspaceCreate
from app.services.crawler import CrawlError, validate_public_url
from app.services.audit_workflow import process_audit
from app.services.workflow import WorkflowError, execute_safe_action, revise_task, transition_task
from app.workers.audit_worker import enqueue_audit
from app.core.security import get_current_user
from app.models import User, WorkspaceMembership

router = APIRouter(prefix="/api/v1", tags=["workspaces-and-workflows"], dependencies=[Depends(get_current_user)])


def required(model, identifier: str, db: Session):
    item = db.get(model, identifier)
    if not item:
        raise HTTPException(status_code=404, detail="Resource not found.")
    return item


def require_workspace_access(db: Session, user: User, workspace_id: str, write: bool = False) -> WorkspaceMembership:
    membership = db.scalar(select(WorkspaceMembership).where(WorkspaceMembership.workspace_id == workspace_id, WorkspaceMembership.user_id == user.id))
    if not membership or (write and membership.role == "viewer"):
        raise HTTPException(status_code=404, detail="Resource not found.")
    return membership


def require_business_access(db: Session, user: User, business_id: str, write: bool = False) -> Business:
    business = required(Business, business_id, db)
    require_workspace_access(db, user, business.workspace_id, write)
    return business


def require_task_access(db: Session, user: User, task_id: str, write: bool = False) -> Task:
    task = required(Task, task_id, db)
    require_business_access(db, user, task.business_id, write)
    return task


@router.post("/workspaces", status_code=status.HTTP_201_CREATED)
def create_workspace(payload: WorkspaceCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    workspace = Workspace(name=payload.name)
    db.add(workspace); db.flush(); db.add(WorkspaceMembership(workspace_id=workspace.id, user_id=user.id, role="owner")); db.commit(); db.refresh(workspace)
    return {"id": workspace.id, "name": workspace.name, "created_at": workspace.created_at}


@router.get("/workspaces")
def list_workspaces(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    statement = select(Workspace).join(WorkspaceMembership).where(WorkspaceMembership.user_id == user.id).order_by(Workspace.created_at.desc())
    return [{"id": item.id, "name": item.name, "created_at": item.created_at} for item in db.scalars(statement)]


@router.post("/businesses", status_code=status.HTTP_201_CREATED)
def create_business(payload: BusinessCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    required(Workspace, payload.workspace_id, db)
    require_workspace_access(db, user, payload.workspace_id, write=True)
    try:
        validate_public_url(str(payload.website_url))
    except CrawlError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    business = Business(workspace_id=payload.workspace_id, name=payload.name, website_url=str(payload.website_url), industry=payload.industry, description=payload.description, growth_goal=payload.growth_goal)
    db.add(business); db.commit(); db.refresh(business)
    return {"id": business.id, "workspace_id": business.workspace_id, "name": business.name, "website_url": business.website_url}


@router.get("/businesses/{business_id}")
def get_business(business_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    business = require_business_access(db, user, business_id)
    return {"id": business.id, "workspace_id": business.workspace_id, "name": business.name, "website_url": business.website_url, "industry": business.industry, "growth_goal": business.growth_goal}


@router.post("/businesses/{business_id}/audits", status_code=status.HTTP_202_ACCEPTED)
def start_audit(business_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Queue an audit; local development may process it inline."""
    business = require_business_access(db, user, business_id, write=True)
    audit = Audit(business_id=business.id, status="queued", model=settings.gemini_model, prompt_version=settings.audit_prompt_version)
    db.add(audit); db.commit(); db.refresh(audit)
    if settings.run_audits_inline:
        audit = process_audit(db, audit.id)
    else:
        try:
            enqueue_audit(audit.id)
        except Exception as exc:
            audit.status = "failed"; audit.error = "Queue unavailable."; db.commit()
            raise HTTPException(status_code=503, detail="Audit queue is unavailable.") from exc
    return {"audit_id": audit.id, "status": audit.status}


@router.get("/audits/{audit_id}")
def get_audit(audit_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    audit = required(Audit, audit_id, db)
    require_business_access(db, user, audit.business_id)
    return {"id": audit.id, "business_id": audit.business_id, "status": audit.status, "summary": audit.summary, "error": audit.error, "created_at": audit.created_at, "completed_at": audit.completed_at}


@router.get("/audits/{audit_id}/findings")
def list_findings(audit_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    audit = required(Audit, audit_id, db); require_business_access(db, user, audit.business_id)
    return [{"id": row.id, "source": row.source, "created_at": row.created_at, **row.payload} for row in db.scalars(select(FindingRecord).where(FindingRecord.audit_id == audit_id))]


@router.get("/businesses/{business_id}/tasks")
def list_tasks(business_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_business_access(db, user, business_id)
    return [{"id": task.id, "title": task.title, "status": task.status, "output": task.output, "output_version": task.output_version, "approval_version": task.approval_version} for task in db.scalars(select(Task).where(Task.business_id == business_id))]


@router.post("/tasks/{task_id}/generate")
def generate_task(task_id: str, payload: TaskRevision, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = require_task_access(db, user, task_id, write=True)
    try: revise_task(task, payload.output)
    except WorkflowError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit(); return {"id": task.id, "status": task.status, "output_version": task.output_version}


@router.post("/tasks/{task_id}/approve")
def approve_task(task_id: str, payload: TaskAction, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = require_task_access(db, user, task_id, write=True)
    try: transition_task(task, "approved"); task.approval_version = task.output_version
    except WorkflowError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit(); return {"id": task.id, "status": task.status, "approved_output_version": task.approval_version}


@router.post("/tasks/{task_id}/reject")
def reject_task(task_id: str, payload: TaskAction, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = require_task_access(db, user, task_id, write=True)
    try: transition_task(task, "rejected")
    except WorkflowError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit(); return {"id": task.id, "status": task.status}


@router.post("/tasks/{task_id}/revise")
def request_revision(task_id: str, payload: TaskAction, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = require_task_access(db, user, task_id, write=True)
    try: transition_task(task, "revision_requested")
    except WorkflowError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit(); return {"id": task.id, "status": task.status}


@router.post("/tasks/{task_id}/execute")
def execute_task(task_id: str, payload: ExecuteTask, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = require_task_access(db, user, task_id, write=True)
    try: execution = execute_safe_action(db, task, payload.action, payload.idempotency_key)
    except WorkflowError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.commit(); return {"id": execution.id, "status": execution.status, "result": execution.result}


@router.get("/agent-runs/{run_id}")
def get_agent_run(run_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    run = required(AgentRun, run_id, db)
    if run.audit_id:
        audit = required(Audit, run.audit_id, db); require_business_access(db, user, audit.business_id)
    elif run.task_id:
        require_task_access(db, user, run.task_id)
    return {"id": run.id, "agent": run.agent, "status": run.status, "model": run.model, "prompt_version": run.prompt_version, "latency_ms": run.latency_ms, "usage": run.usage, "output": run.output}


@router.get("/analytics/overview")
def analytics_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    business_ids = select(Business.id).join(WorkspaceMembership).where(WorkspaceMembership.user_id == user.id)
    audits = db.scalar(select(func.count()).select_from(Audit).where(Audit.business_id.in_(business_ids))) or 0
    completed = db.scalar(select(func.count()).select_from(Audit).where(Audit.business_id.in_(business_ids), Audit.status == "completed")) or 0
    tasks = db.scalar(select(func.count()).select_from(Task).where(Task.business_id.in_(business_ids))) or 0
    approved = db.scalar(select(func.count()).select_from(Task).where(Task.business_id.in_(business_ids), Task.status.in_(["approved", "executed"]))) or 0
    return {"sample_size": {"audits": audits, "tasks": tasks}, "definitions": {"audit_completion_rate": "completed audits divided by started audits", "task_approval_rate": "approved or executed tasks divided by all tasks"}, "audit_completion_rate": completed / audits if audits else None, "task_approval_rate": approved / tasks if tasks else None}


@router.post("/evaluations/run", status_code=status.HTTP_201_CREATED)
def start_evaluation(db: Session = Depends(get_db)):
    report = run_evaluations()
    evaluation = EvaluationRun(dataset_version=str(report["dataset_version"]), status="completed", report=report)
    db.add(evaluation); db.commit(); db.refresh(evaluation)
    return {"id": evaluation.id, **report}


@router.get("/evaluations/{evaluation_id}")
def get_evaluation(evaluation_id: str, db: Session = Depends(get_db)):
    evaluation = required(EvaluationRun, evaluation_id, db)
    return {"id": evaluation.id, "status": evaluation.status, "dataset_version": evaluation.dataset_version, "created_at": evaluation.created_at, "report": evaluation.report}
