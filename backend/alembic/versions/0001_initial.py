"""initial product schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-04
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("workspaces", sa.Column("id", sa.String(36), primary_key=True), sa.Column("name", sa.String(120), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("businesses", sa.Column("id", sa.String(36), primary_key=True), sa.Column("workspace_id", sa.String(36), sa.ForeignKey("workspaces.id"), nullable=False), sa.Column("name", sa.String(120), nullable=False), sa.Column("website_url", sa.String(2048), nullable=False), sa.Column("industry", sa.String(120), nullable=False), sa.Column("description", sa.Text()), sa.Column("growth_goal", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("audits", sa.Column("id", sa.String(36), primary_key=True), sa.Column("business_id", sa.String(36), sa.ForeignKey("businesses.id"), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("summary", sa.JSON()), sa.Column("model", sa.String(120)), sa.Column("prompt_version", sa.String(80)), sa.Column("error", sa.Text()), sa.Column("attempt_count", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("completed_at", sa.DateTime(timezone=True)))
    op.create_table("website_pages", sa.Column("id", sa.String(36), primary_key=True), sa.Column("audit_id", sa.String(36), sa.ForeignKey("audits.id"), nullable=False), sa.Column("url", sa.String(2048), nullable=False), sa.Column("status_code", sa.Integer()), sa.Column("evidence", sa.JSON(), nullable=False), sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("findings", sa.Column("id", sa.String(36), primary_key=True), sa.Column("audit_id", sa.String(36), sa.ForeignKey("audits.id"), nullable=False), sa.Column("source", sa.String(30), nullable=False), sa.Column("payload", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("tasks", sa.Column("id", sa.String(36), primary_key=True), sa.Column("business_id", sa.String(36), sa.ForeignKey("businesses.id"), nullable=False), sa.Column("finding_id", sa.String(36), sa.ForeignKey("findings.id")), sa.Column("title", sa.String(200), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("output", sa.JSON(), nullable=False), sa.Column("output_version", sa.Integer(), nullable=False), sa.Column("approval_version", sa.Integer()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("agent_runs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("audit_id", sa.String(36), sa.ForeignKey("audits.id")), sa.Column("task_id", sa.String(36), sa.ForeignKey("tasks.id")), sa.Column("agent", sa.String(80), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("model", sa.String(120)), sa.Column("prompt_version", sa.String(80)), sa.Column("latency_ms", sa.Integer()), sa.Column("usage", sa.JSON(), nullable=False), sa.Column("output", sa.JSON()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("execution_logs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("task_id", sa.String(36), sa.ForeignKey("tasks.id"), nullable=False), sa.Column("idempotency_key", sa.String(120), nullable=False, unique=True), sa.Column("action", sa.String(40), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("result", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("evaluation_runs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("dataset_version", sa.String(80), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("report", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))


def downgrade() -> None:
    for table in ("evaluation_runs", "execution_logs", "agent_runs", "tasks", "findings", "website_pages", "audits", "businesses", "workspaces"):
        op.drop_table(table)
