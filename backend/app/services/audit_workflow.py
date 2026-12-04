"""Audit orchestration shared by inline development and the Redis worker."""
import time

from sqlalchemy.orm import Session

from app.agents.seo_agent import analyse_website
from app.config import settings
from app.models import AgentRun, Audit, Business, FindingRecord, Task, WebsitePage, now
from app.services.crawler import CrawlError, crawl_website
from app.services.seo_rules import analyse_page


def _create_task(db: Session, business_id: str, finding_id: str, title: str, evidence: str, recommendation: str, source: str) -> None:
    db.add(Task(business_id=business_id, finding_id=finding_id, title=title, status="pending_review", output={"recommendation": recommendation, "evidence": evidence, "source": source}))


def process_audit(db: Session, audit_id: str) -> Audit:
    audit = db.get(Audit, audit_id)
    if audit is None:
        raise ValueError("Audit not found.")
    if audit.status == "completed":
        return audit
    business = db.get(Business, audit.business_id)
    if business is None:
        raise ValueError("Business not found.")
    audit.status = "running"; audit.attempt_count += 1; db.commit()
    crawl_run = AgentRun(audit_id=audit.id, agent="crawler_and_rules", status="running", prompt_version=settings.audit_prompt_version)
    db.add(crawl_run); db.commit()
    started = time.perf_counter()
    try:
        crawl_data = crawl_website(business.website_url)
        db.add(WebsitePage(audit_id=audit.id, url=crawl_data["url"], status_code=crawl_data["status_code"], evidence=crawl_data))
        deterministic = analyse_page(crawl_data)
        for finding in deterministic:
            record = FindingRecord(audit_id=audit.id, source="deterministic", payload=finding.model_dump())
            db.add(record); db.flush()
            _create_task(db, business.id, record.id, finding.title, finding.evidence, finding.recommendation, "deterministic")
        crawl_run.status = "completed"; crawl_run.output = {"finding_count": len(deterministic)}
        audit.summary = {"website_url": crawl_data["url"], "page_title": crawl_data["title"], "pages_analysed": 1, "deterministic_findings": len(deterministic), "limitations": ["One public page was crawled.", "No analytics, rankings, or conversion data were accessed."]}
        db.commit()
    except CrawlError as exc:
        crawl_run.status = "failed"; crawl_run.output = {"error": str(exc)}; audit.status = "failed"; audit.error = str(exc); db.commit(); return audit
    finally:
        crawl_run.latency_ms = round((time.perf_counter() - started) * 1000); db.commit()

    ai_run = AgentRun(audit_id=audit.id, agent="seo_agent", status="running", model=settings.gemini_model, prompt_version=settings.audit_prompt_version)
    db.add(ai_run); db.commit(); started = time.perf_counter()
    try:
        report = analyse_website(business.name, business.industry, business.growth_goal, crawl_data)
        for finding in report.findings:
            record = FindingRecord(audit_id=audit.id, source="gemini", payload=finding.model_dump())
            db.add(record); db.flush()
            _create_task(db, business.id, record.id, finding.title, finding.evidence, finding.recommendation, "gemini")
        ai_run.status = "completed"; ai_run.output = report.model_dump()
    except Exception as exc:
        # Deterministic results remain usable, but the model failure is fully visible.
        ai_run.status = "failed"; ai_run.output = {"error": type(exc).__name__}
    finally:
        ai_run.latency_ms = round((time.perf_counter() - started) * 1000)
        audit.status = "completed"; audit.completed_at = now(); db.commit()
    return audit
