from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class BusinessCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=2, max_length=120)
    website_url: HttpUrl
    industry: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    growth_goal: str = Field(min_length=5, max_length=500)


class TaskAction(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


class TaskRevision(BaseModel):
    output: dict
    note: str | None = Field(default=None, max_length=1000)


class ExecuteTask(BaseModel):
    action: Literal["save_draft", "mark_complete", "export_content"]
    idempotency_key: str = Field(min_length=8, max_length=120)
