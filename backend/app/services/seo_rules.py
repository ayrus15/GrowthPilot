"""Deterministic, evidence-led SEO checks for crawled public pages."""

from app.schemas.audit import DeterministicFinding


def _finding(
    *, rule_id: str, title: str, severity: str, evidence: str, url: str, recommendation: str
) -> DeterministicFinding:
    return DeterministicFinding(
        rule_id=rule_id,
        title=title,
        severity=severity,  # type: ignore[arg-type]
        category="technical_seo",
        evidence=evidence,
        affected_url=url,
        recommendation=recommendation,
    )


def analyse_page(crawl_data: dict[str, object]) -> list[DeterministicFinding]:
    """Return factual checks only; this module makes no ranking claims."""
    url = str(crawl_data["url"])
    title = str(crawl_data.get("title") or "").strip()
    description = str(crawl_data.get("description") or "").strip()
    headings = crawl_data.get("headings", {})
    if not isinstance(headings, dict):
        headings = {}
    h1s = headings.get("h1", [])
    canonical_url = str(crawl_data.get("canonical_url") or "").strip()
    findings: list[DeterministicFinding] = []

    if not title:
        findings.append(_finding(rule_id="missing_title", title="Missing page title", severity="high", evidence="No non-empty <title> element was extracted.", url=url, recommendation="Add a concise, descriptive title that reflects this page's purpose."))
    elif len(title) < 20 or len(title) > 70:
        findings.append(_finding(rule_id="title_length_guidance", title="Title length outside configured guidance", severity="low", evidence=f"The extracted title is {len(title)} characters long: {title!r}.", url=url, recommendation="Review whether the title is clear and concise; this is editorial guidance, not a ranking guarantee."))
    if not description:
        findings.append(_finding(rule_id="missing_meta_description", title="Missing meta description", severity="medium", evidence="No non-empty meta description was extracted.", url=url, recommendation="Add a human-readable meta description that accurately summarises the page."))
    if not h1s:
        findings.append(_finding(rule_id="missing_h1", title="Missing H1 heading", severity="medium", evidence="No H1 heading was extracted.", url=url, recommendation="Add one descriptive H1 that states the page's main topic."))
    elif len(h1s) > 1:
        findings.append(_finding(rule_id="multiple_h1", title="Multiple H1 headings", severity="low", evidence=f"{len(h1s)} H1 headings were extracted: {', '.join(map(str, h1s[:3]))}.", url=url, recommendation="Review the document outline and use heading levels intentionally."))
    if not canonical_url:
        findings.append(_finding(rule_id="missing_canonical", title="Missing canonical URL", severity="low", evidence="No canonical link element was extracted.", url=url, recommendation="Consider declaring a canonical URL if this page can be reached through multiple URLs."))
    image_count = int(crawl_data.get("image_count", 0))
    missing_alt = int(crawl_data.get("images_without_alt", 0))
    if image_count and missing_alt:
        findings.append(_finding(rule_id="missing_image_alt", title="Images without alt text", severity="low", evidence=f"{missing_alt} of {image_count} extracted images have no alt attribute.", url=url, recommendation="Add meaningful alt text for informative images; use empty alt text for decorative images."))
    return findings
