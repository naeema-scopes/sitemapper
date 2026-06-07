import pytest

from app.services.crawler import (
    CrawlerService,
    extract_links,
    extract_metadata,
    normalize_url,
)


class TestNormalizeUrl:
    def test_removes_fragment(self):
        assert normalize_url("https://example.com/page#section") == "https://example.com/page"

    def test_resolves_relative_url(self):
        result = normalize_url("/about", "https://example.com/page")
        assert result == "https://example.com/about"

    def test_preserves_query_params(self):
        result = normalize_url("https://example.com/search?q=test")
        assert result == "https://example.com/search?q=test"

    def test_removes_trailing_slash(self):
        result = normalize_url("https://example.com/page/")
        assert result == "https://example.com/page"

    def test_root_url_keeps_slash(self):
        result = normalize_url("https://example.com/")
        assert result == "https://example.com/"

    def test_resolves_dot_segments(self):
        result = normalize_url("../other", "https://example.com/dir/page")
        assert result == "https://example.com/other"


class TestExtractLinks:
    def test_extracts_internal_links(self):
        html = '''
        <html><body>
        <a href="/about">About</a>
        <a href="/contact">Contact</a>
        </body></html>
        '''
        links = extract_links(html, "https://example.com/")
        assert len(links) == 2
        assert all(is_internal for _, is_internal in links)

    def test_extracts_external_links(self):
        html = '''
        <html><body>
        <a href="https://other.com/page">External</a>
        </body></html>
        '''
        links = extract_links(html, "https://example.com/")
        assert len(links) == 1
        assert links[0][1] is False  # is_internal = False

    def test_ignores_mailto_links(self):
        html = '''
        <html><body>
        <a href="mailto:test@example.com">Email</a>
        <a href="/about">About</a>
        </body></html>
        '''
        links = extract_links(html, "https://example.com/")
        assert len(links) == 1

    def test_ignores_javascript_links(self):
        html = '''
        <html><body>
        <a href="javascript:void(0)">Click</a>
        <a href="/real">Real</a>
        </body></html>
        '''
        links = extract_links(html, "https://example.com/")
        assert len(links) == 1

    def test_ignores_fragment_only_links(self):
        html = '''
        <html><body>
        <a href="#top">Top</a>
        <a href="/page">Page</a>
        </body></html>
        '''
        links = extract_links(html, "https://example.com/")
        assert len(links) == 1


class TestExtractMetadata:
    def test_extracts_title(self):
        html = "<html><head><title>My Page</title></head><body></body></html>"
        result = extract_metadata(html, "https://example.com")
        assert result.title == "My Page"

    def test_extracts_headings(self):
        html = '''
        <html><body>
        <h1>Main Title</h1>
        <h2>Section 1</h2>
        <h2>Section 2</h2>
        <h3>Subsection</h3>
        </body></html>
        '''
        result = extract_metadata(html, "https://example.com")
        assert result.headings["h1"] == ["Main Title"]
        assert len(result.headings["h2"]) == 2
        assert result.headings["h3"] == ["Subsection"]

    def test_extracts_meta_description(self):
        html = '''
        <html><head>
        <meta name="description" content="A test page about testing">
        </head><body></body></html>
        '''
        result = extract_metadata(html, "https://example.com")
        assert result.meta_description == "A test page about testing"

    def test_missing_meta_description(self):
        html = "<html><head></head><body>Hello</body></html>"
        result = extract_metadata(html, "https://example.com")
        assert result.meta_description is None

    def test_word_count(self):
        html = "<html><body><p>One two three four five</p></body></html>"
        result = extract_metadata(html, "https://example.com")
        assert result.word_count == 5

    def test_alt_tags_present(self):
        html = '<html><body><img src="img.jpg" alt="Description"></body></html>'
        result = extract_metadata(html, "https://example.com")
        assert result.has_alt_tags is True

    def test_alt_tags_missing(self):
        html = '<html><body><img src="img.jpg"></body></html>'
        result = extract_metadata(html, "https://example.com")
        assert result.has_alt_tags is False

    def test_no_images_has_alt_tags_true(self):
        html = "<html><body><p>No images here</p></body></html>"
        result = extract_metadata(html, "https://example.com")
        assert result.has_alt_tags is True


@pytest.mark.asyncio
@pytest.mark.httpx_mock(can_send_already_matched_responses=True, assert_all_responses_were_requested=False)
async def test_respects_max_depth(httpx_mock):
    """Test that crawler respects max_depth."""
    # Page at depth 0
    httpx_mock.add_response(
        url="https://example.com/",
        html='<html><head><title>Home</title></head><body><a href="/level1">Level 1</a></body></html>',
        headers={"content-type": "text/html"},
    )
    # Page at depth 1
    httpx_mock.add_response(
        url="https://example.com/level1",
        html='<html><head><title>Level 1</title></head><body><a href="/level2">Level 2</a></body></html>',
        headers={"content-type": "text/html"},
    )
    # Page at depth 2 (should NOT be visited with max_depth=1)
    httpx_mock.add_response(
        url="https://example.com/level2",
        html='<html><head><title>Level 2</title></head><body></body></html>',
        headers={"content-type": "text/html"},
    )

    crawler = CrawlerService(rate_limit=0)
    pages, links = await crawler.crawl("https://example.com/", max_depth=1)

    # Should visit depth 0 and depth 1, but not depth 2
    urls = [p.url for p in pages]
    assert "https://example.com/" in urls
    assert "https://example.com/level1" in urls
    assert "https://example.com/level2" not in urls
