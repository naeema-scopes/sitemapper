import pytest

from app.services.seo import SeoAnalyzer, SeoReport


class FakePage:
    def __init__(
        self,
        url="https://example.com",
        title=None,
        has_alt_tags=True,
        meta_description=None,
    ):
        self.url = url
        self.title = title
        self.has_alt_tags = has_alt_tags
        self.meta_description = meta_description


class FakeLink:
    def __init__(self, source_url="", target_url="", is_broken=False):
        self.source_url = source_url
        self.target_url = target_url
        self.is_broken = is_broken


@pytest.fixture
def analyzer():
    return SeoAnalyzer()


class TestMissingAltTags:
    def test_identifies_missing_alt_tags(self, analyzer):
        pages = [
            FakePage(url="https://example.com/1", has_alt_tags=False, title="P1", meta_description="d"),
            FakePage(url="https://example.com/2", has_alt_tags=True, title="P2", meta_description="d"),
            FakePage(url="https://example.com/3", has_alt_tags=False, title="P3", meta_description="d"),
        ]
        report = analyzer.analyze(pages, [])
        assert report.missing_alt_count == 2

    def test_no_missing_alt_tags(self, analyzer):
        pages = [
            FakePage(url="https://example.com/1", has_alt_tags=True, title="P1", meta_description="d"),
            FakePage(url="https://example.com/2", has_alt_tags=True, title="P2", meta_description="d"),
        ]
        report = analyzer.analyze(pages, [])
        assert report.missing_alt_count == 0


class TestBrokenLinks:
    def test_flags_broken_links(self, analyzer):
        pages = [FakePage(title="P1", meta_description="d")]
        links = [
            FakeLink(is_broken=True),
            FakeLink(is_broken=False),
            FakeLink(is_broken=True),
        ]
        report = analyzer.analyze(pages, links)
        assert report.broken_link_count == 2

    def test_no_broken_links(self, analyzer):
        pages = [FakePage(title="P1", meta_description="d")]
        links = [
            FakeLink(is_broken=False),
            FakeLink(is_broken=False),
        ]
        report = analyzer.analyze(pages, links)
        assert report.broken_link_count == 0


class TestMissingMetaDescription:
    def test_flags_pages_without_meta(self, analyzer):
        pages = [
            FakePage(url="https://example.com/1", meta_description=None, title="P1"),
            FakePage(url="https://example.com/2", meta_description="Has meta", title="P2"),
            FakePage(url="https://example.com/3", meta_description="", title="P3"),
        ]
        report = analyzer.analyze(pages, [])
        assert report.pages_without_meta == 2  # None and empty string

    def test_all_pages_have_meta(self, analyzer):
        pages = [
            FakePage(url="https://example.com/1", meta_description="Meta 1", title="P1"),
            FakePage(url="https://example.com/2", meta_description="Meta 2", title="P2"),
        ]
        report = analyzer.analyze(pages, [])
        assert report.pages_without_meta == 0


class TestSeoScore:
    def test_perfect_score(self, analyzer):
        pages = [
            FakePage(
                url="https://example.com/1",
                title="Page 1",
                has_alt_tags=True,
                meta_description="Good description",
            ),
            FakePage(
                url="https://example.com/2",
                title="Page 2",
                has_alt_tags=True,
                meta_description="Another description",
            ),
        ]
        links = [FakeLink(is_broken=False), FakeLink(is_broken=False)]
        report = analyzer.analyze(pages, links)
        assert report.overall_score == 100

    def test_low_score_with_issues(self, analyzer):
        pages = [
            FakePage(
                url="https://example.com/1",
                title="Duplicate",
                has_alt_tags=False,
                meta_description=None,
            ),
            FakePage(
                url="https://example.com/2",
                title="Duplicate",
                has_alt_tags=False,
                meta_description=None,
            ),
        ]
        links = [FakeLink(is_broken=True)]
        report = analyzer.analyze(pages, links)
        assert report.overall_score < 50

    def test_empty_pages_zero_score(self, analyzer):
        report = analyzer.analyze([], [])
        assert report.overall_score == 0

    def test_score_between_0_and_100(self, analyzer):
        pages = [
            FakePage(url=f"https://example.com/{i}", title=f"P{i}", meta_description="m")
            for i in range(10)
        ]
        links = [FakeLink(is_broken=False) for _ in range(20)]
        report = analyzer.analyze(pages, links)
        assert 0 <= report.overall_score <= 100


class TestDuplicateTitles:
    def test_detects_duplicate_titles(self, analyzer):
        pages = [
            FakePage(url="https://example.com/1", title="Same Title", meta_description="d"),
            FakePage(url="https://example.com/2", title="Same Title", meta_description="d"),
            FakePage(url="https://example.com/3", title="Unique Title", meta_description="d"),
        ]
        report = analyzer.analyze(pages, [])
        assert "Same Title" in report.duplicate_titles
        assert len(report.duplicate_titles) == 1

    def test_no_duplicate_titles(self, analyzer):
        pages = [
            FakePage(url="https://example.com/1", title="Title 1", meta_description="d"),
            FakePage(url="https://example.com/2", title="Title 2", meta_description="d"),
        ]
        report = analyzer.analyze(pages, [])
        assert len(report.duplicate_titles) == 0
