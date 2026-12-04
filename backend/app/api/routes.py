import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException
from starlette.concurrency import run_in_threadpool

from app.agents.seo_agent import analyse_website
from app.schemas.audit import AuditRequest, AuditResponse
from app.config import settings
from app.services.crawler import CrawlError, crawl_website
from app.core.security import get_current_user
from app.services.seo_rules import analyse_page

router = APIRouter(prefix="/api/v1", tags=["audits"], dependencies=[Depends(get_current_user)])
logger = logging.getLogger(__name__)


@router.post("/audits", response_model=AuditResponse)
async def create_audit(payload: AuditRequest):
    audit_id = str(uuid.uuid4())
    try:
        crawl_data = await run_in_threadpool(crawl_website, str(payload.website_url))
        report = await run_in_threadpool(
            analyse_website,
            payload.business_name,
            payload.industry,
            payload.growth_goal,
            crawl_data,
        )
        return AuditResponse(
            audit_id=audit_id,
            website_url=crawl_data["url"],
            page_title=crawl_data["title"],
            page_description=crawl_data["description"],
            pages_analysed=1,
            report=report,
            model=settings.gemini_model,
            prompt_version=settings.audit_prompt_version,
            deterministic_findings=analyse_page(crawl_data),
        )
    except CrawlError as exc:
        logger.info("audit_rejected audit_id=%s reason=%s", audit_id, type(exc).__name__)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.warning("audit_unavailable audit_id=%s reason=%s", audit_id, type(exc).__name__)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("audit_failed audit_id=%s", audit_id)
        raise HTTPException(status_code=502, detail=f"Audit generation failed: {type(exc).__name__}") from exc
