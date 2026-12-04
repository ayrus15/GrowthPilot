from typing import Literal
from pydantic import BaseModel, Field, HttpUrl


class AuditRequest(BaseModel):
    website_url: HttpUrl
    business_name: str = Field(min_length=2, max_length=120)
    industry: str = Field(min_length=2, max_length=120)
    growth_goal: str = Field(min_length=5, max_length=500)


class Finding(BaseModel):
    category: Literal["technical_seo", "content", "conversion", "trust", "opportunity"]
    title: str = Field(max_length=160)
    evidence: str = Field(max_length=600)
    recommendation: str = Field(max_length=800)
    priority: Literal["high", "medium", "low"]
    confidence: float = Field(ge=0, le=1)


class DeterministicFinding(BaseModel):
    category: Literal["technical_seo", "content"]
    rule_id: str = Field(max_length=80)
    title: str = Field(max_length=160)
    severity: Literal["high", "medium", "low"]
    evidence: str = Field(max_length=600)
    affected_url: str = Field(max_length=2048)
    recommendation: str = Field(max_length=800)


class AuditReport(BaseModel):
    executive_summary: str = Field(max_length=1200)
    strengths: list[str] = Field(max_length=8)
    findings: list[Finding] = Field(max_length=15)
    next_steps: list[str] = Field(max_length=8)
    limitations: list[str] = Field(max_length=8)


class AuditResponse(BaseModel):
    audit_id: str
    website_url: str
    page_title: str | None
    page_description: str | None
    pages_analysed: int
    report: AuditReport
    model: str
    prompt_version: str
    deterministic_findings: list[DeterministicFinding]
