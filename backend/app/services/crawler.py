import asyncio
import re
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse, urlunparse

import httpx
from bs4 import BeautifulSoup


@dataclass
class PageData:
    url: str
    title: str | None = None
    status_code: int = 0
    depth: int = 0
    headings: dict = field(default_factory=dict)
    meta_description: str | None = None
    has_alt_tags: bool = True
    word_count: int = 0
    links: list[str] = field(default_factory=list)


@dataclass
class LinkData:
    source_url: str
    target_url: str
    is_internal: bool = True
    is_broken: bool = False


def normalize_url(url: str, base_url: str | None = None) -> str:
    """Normalize a URL by resolving relative paths, removing fragments and trailing slashes."""
    if base_url:
        url = urljoin(base_url, url)

    parsed = urlparse(url)

    # Remove fragment
    normalized = urlunparse(
        (parsed.scheme, parsed.netloc, parsed.path.rstrip("/") or "/", parsed.params, parsed.query, "")
    )
    return normalized


def is_same_domain(url: str, base_url: str) -> bool:
    """Check if a URL belongs to the same domain as the base URL."""
    parsed = urlparse(url)
    base_parsed = urlparse(base_url)
    return parsed.netloc == base_parsed.netloc


def extract_links(html: str, page_url: str) -> list[tuple[str, bool]]:
    """Extract all links from HTML, returning (normalized_url, is_internal) tuples."""
    soup = BeautifulSoup(html, "lxml")
    links = []

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()

        # Skip non-HTTP links
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue

        normalized = normalize_url(href, page_url)
        parsed = urlparse(normalized)

        # Only process http/https
        if parsed.scheme not in ("http", "https"):
            continue

        internal = is_same_domain(normalized, page_url)
        links.append((normalized, internal))

    return links


def extract_metadata(html: str, url: str) -> PageData:
    """Extract page metadata from HTML."""
    soup = BeautifulSoup(html, "lxml")

    # Title
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else None

    # Headings
    headings = {}
    for level in range(1, 7):
        tag_name = f"h{level}"
        found = soup.find_all(tag_name)
        if found:
            headings[tag_name] = [h.get_text(strip=True) for h in found]

    # Meta description
    meta_desc = None
    meta_tag = soup.find("meta", attrs={"name": "description"})
    if meta_tag:
        meta_desc = meta_tag.get("content", "").strip()

    # Alt tags check
    images = soup.find_all("img")
    has_alt_tags = all(img.get("alt") for img in images) if images else True

    # Word count (text content only)
    text = soup.get_text(separator=" ", strip=True)
    word_count = len(text.split())

    # Links
    links_data = extract_links(html, url)
    link_urls = [link[0] for link in links_data]

    return PageData(
        url=url,
        title=title,
        headings=headings,
        meta_description=meta_desc,
        has_alt_tags=has_alt_tags,
        word_count=word_count,
        links=link_urls,
    )


class CrawlerService:
    """Web crawler using BFS traversal."""

    def __init__(self, rate_limit: float = 1.0):
        self.rate_limit = rate_limit  # seconds between requests

    async def crawl(
        self,
        url: str,
        max_depth: int = 3,
        on_progress: callable = None,
    ) -> tuple[list[PageData], list[LinkData]]:
        """
        Crawl a website using BFS traversal up to max_depth.
        Returns lists of PageData and LinkData.
        """
        start_url = normalize_url(url)
        visited: set[str] = set()
        pages: list[PageData] = []
        links: list[LinkData] = []

        # BFS queue: (url, depth)
        queue: list[tuple[str, int]] = [(start_url, 0)]

        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=30.0,
            headers={"User-Agent": "SiteMapper/1.0"},
        ) as client:
            while queue:
                current_url, depth = queue.pop(0)

                if current_url in visited:
                    continue
                visited.add(current_url)

                try:
                    # Rate limiting
                    if len(visited) > 1:
                        await asyncio.sleep(self.rate_limit)

                    response = await client.get(current_url)
                    content_type = response.headers.get("content-type", "")

                    # Only process HTML pages
                    if "text/html" not in content_type:
                        page_data = PageData(
                            url=current_url,
                            status_code=response.status_code,
                            depth=depth,
                        )
                        pages.append(page_data)
                        continue

                    html = response.text
                    page_data = extract_metadata(html, current_url)
                    page_data.status_code = response.status_code
                    page_data.depth = depth

                    pages.append(page_data)

                    # Extract and process links
                    page_links = extract_links(html, current_url)
                    for link_url, is_internal in page_links:
                        link_data = LinkData(
                            source_url=current_url,
                            target_url=link_url,
                            is_internal=is_internal,
                        )
                        links.append(link_data)

                        # Only follow internal links within depth limit
                        if (
                            is_internal
                            and depth < max_depth
                            and link_url not in visited
                        ):
                            queue.append((link_url, depth + 1))

                    if on_progress:
                        await on_progress(len(pages), current_url)

                except httpx.RequestError:
                    page_data = PageData(
                        url=current_url,
                        status_code=0,
                        depth=depth,
                    )
                    pages.append(page_data)

        return pages, links

    def crawl_sync(
        self,
        url: str,
        max_depth: int = 3,
        on_progress: callable = None,
    ) -> tuple[list[PageData], list[LinkData]]:
        """
        Synchronous version of crawl for use in Celery tasks.
        Uses httpx.Client instead of AsyncClient.
        """
        import time

        start_url = normalize_url(url)
        visited: set[str] = set()
        pages: list[PageData] = []
        links: list[LinkData] = []

        queue: list[tuple[str, int]] = [(start_url, 0)]

        with httpx.Client(
            follow_redirects=True,
            timeout=30.0,
            headers={"User-Agent": "SiteMapper/1.0"},
        ) as client:
            while queue:
                current_url, depth = queue.pop(0)

                if current_url in visited:
                    continue
                visited.add(current_url)

                try:
                    if len(visited) > 1:
                        time.sleep(self.rate_limit)

                    response = client.get(current_url)
                    content_type = response.headers.get("content-type", "")

                    if "text/html" not in content_type:
                        page_data = PageData(
                            url=current_url,
                            status_code=response.status_code,
                            depth=depth,
                        )
                        pages.append(page_data)
                        continue

                    html = response.text
                    page_data = extract_metadata(html, current_url)
                    page_data.status_code = response.status_code
                    page_data.depth = depth

                    pages.append(page_data)

                    page_links = extract_links(html, current_url)
                    for link_url, is_internal in page_links:
                        link_data = LinkData(
                            source_url=current_url,
                            target_url=link_url,
                            is_internal=is_internal,
                        )
                        links.append(link_data)

                        if (
                            is_internal
                            and depth < max_depth
                            and link_url not in visited
                        ):
                            queue.append((link_url, depth + 1))

                    if on_progress:
                        on_progress(len(pages), current_url)

                except httpx.RequestError:
                    page_data = PageData(
                        url=current_url,
                        status_code=0,
                        depth=depth,
                    )
                    pages.append(page_data)

        return pages, links
