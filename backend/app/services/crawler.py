import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings


class CrawlError(Exception):
    pass


def validate_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise CrawlError("Only valid HTTP or HTTPS website URLs are supported.")
    if parsed.username or parsed.password:
        raise CrawlError("Website URLs must not include credentials.")
    if parsed.port and parsed.port not in {80, 443}:
        raise CrawlError("Only standard HTTP and HTTPS ports are supported.")
    host = parsed.hostname.lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise CrawlError("Local network addresses cannot be crawled.")
    try:
        addresses = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise CrawlError("The website hostname could not be resolved.") from exc
    for item in addresses:
        address = ipaddress.ip_address(item[4][0])
        if not address.is_global:
            raise CrawlError("Private or non-public network addresses cannot be crawled.")


def _is_allowed_by_robots(client: httpx.Client, url: str) -> bool:
    """Perform a small robots check; unavailable robots files are treated as unknown/allowed."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        validate_public_url(robots_url)
        response = client.get(robots_url)
    except (httpx.HTTPError, CrawlError):
        return True
    if response.status_code >= 400 or len(response.content) > 250_000:
        return True
    disallow_all = False
    applies = False
    for raw_line in response.text.splitlines():
        key, _, value = raw_line.partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            applies = value in {"*", "growthpilotbot"}
        elif applies and key == "disallow" and value == "/":
            disallow_all = True
    return not disallow_all


def crawl_website(url: str) -> dict:
    current_url = url
    headers = {"User-Agent": "GrowthPilotBot/0.1 (+website audit; contact: admin@example.com)"}
    try:
        with httpx.Client(timeout=settings.request_timeout_seconds, follow_redirects=False, headers=headers) as client:
            for _ in range(settings.max_redirects + 1):
                validate_public_url(current_url)
                if not _is_allowed_by_robots(client, current_url):
                    raise CrawlError("The website robots.txt disallows crawling this page.")
                response = client.get(current_url)
                if not response.is_redirect:
                    break
                location = response.headers.get("location")
                if not location:
                    raise CrawlError("Website returned a redirect without a destination.")
                redirected_url = urljoin(current_url, location)
                if urlparse(redirected_url).hostname != urlparse(url).hostname:
                    raise CrawlError("Redirects outside the registered hostname are not followed.")
                current_url = redirected_url
            else:
                raise CrawlError("The website exceeded the configured redirect limit.")
    except httpx.HTTPError as exc:
        raise CrawlError(f"Could not retrieve website: {type(exc).__name__}") from exc

    if response.status_code >= 400:
        raise CrawlError(f"Website returned HTTP {response.status_code}.")
    content_type = response.headers.get("content-type", "").lower()
    if "text/html" not in content_type:
        raise CrawlError("The submitted URL did not return an HTML page.")
    if len(response.content) > settings.max_crawl_bytes:
        raise CrawlError("The page is larger than the configured crawl limit.")

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else None
    description_tag = soup.find("meta", attrs={"name": "description"})
    description = description_tag.get("content", "").strip() if description_tag else None
    headings = {tag: [node.get_text(" ", strip=True)[:240] for node in soup.find_all(tag)[:20]] for tag in ["h1", "h2", "h3", "h4", "h5", "h6"]}
    links = [
        {"text": node.get_text(" ", strip=True)[:120], "href": node.get("href", "")[:500]}
        for node in soup.find_all("a", href=True)[:40]
    ]
    images = soup.find_all("img")[:40]
    canonical = soup.find("link", attrs={"rel": lambda value: value and "canonical" in value})
    text = " ".join(soup.stripped_strings)
    return {
        "url": str(response.url),
        "status_code": response.status_code,
        "title": title,
        "description": description,
        "canonical_url": canonical.get("href", "").strip() if canonical else None,
        "headings": headings,
        "links": links,
        "image_count": len(images),
        "images_without_alt": sum(1 for image in images if not image.get("alt")),
        "word_count": len(text.split()),
        "visible_text": text[:settings.max_visible_text_characters],
    }
