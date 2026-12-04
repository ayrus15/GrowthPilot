from app.schemas.audit import AuditReport, Finding
from app.services.crawler import CrawlError, validate_public_url
from app.services.seo_rules import analyse_page


def test_audit_report_accepts_valid_finding():
    report = AuditReport(
        executive_summary="The homepage has basic content but lacks descriptive metadata.",
        strengths=["A clear H1 is present."],
        findings=[Finding(
            category="technical_seo",
            title="Missing meta description",
            evidence="The crawled homepage has no meta description tag.",
            recommendation="Write a concise description aligned with the page intent.",
            priority="high",
            confidence=0.99,
        )],
        next_steps=["Add and verify a meta description."],
        limitations=["Only the homepage was crawled."],
    )
    assert report.findings[0].priority == "high"


def test_deterministic_rules_include_page_evidence():
    findings = analyse_page({
        "url": "https://example.com/",
        "title": "Short",
        "description": None,
        "canonical_url": None,
        "headings": {"h1": ["First", "Second"]},
        "image_count": 2,
        "images_without_alt": 1,
    })
    assert {finding.rule_id for finding in findings} >= {
        "title_length_guidance", "missing_meta_description", "multiple_h1", "missing_canonical", "missing_image_alt"
    }
    assert all(finding.affected_url == "https://example.com/" for finding in findings)


def test_url_validation_rejects_non_http_protocol():
    try:
        validate_public_url("file:///etc/passwd")
    except CrawlError as exc:
        assert "HTTP or HTTPS" in str(exc)
    else:
        raise AssertionError("Expected URL validation to fail")
