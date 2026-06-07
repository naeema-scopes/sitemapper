from dataclasses import dataclass, field


@dataclass
class SeoReport:
    missing_alt_count: int = 0
    broken_link_count: int = 0
    pages_without_meta: int = 0
    duplicate_titles: list[str] = field(default_factory=list)
    overall_score: int = 0
    total_pages: int = 0
    total_links: int = 0


class SeoAnalyzer:
    """Analyzes crawled pages and links for SEO issues."""

    def analyze(self, pages: list, links: list) -> SeoReport:
        """
        Analyze pages and links for SEO issues.

        Args:
            pages: List of Page model instances or PageData objects
            links: List of Link model instances or LinkData objects

        Returns:
            SeoReport with analysis results
        """
        report = SeoReport()
        report.total_pages = len(pages)
        report.total_links = len(links)

        if not pages:
            report.overall_score = 0
            return report

        # Check for missing alt tags
        for page in pages:
            has_alt = getattr(page, "has_alt_tags", True)
            if not has_alt:
                report.missing_alt_count += 1

        # Check for broken links
        for link in links:
            is_broken = getattr(link, "is_broken", False)
            if is_broken:
                report.broken_link_count += 1

        # Check for missing meta descriptions
        for page in pages:
            meta = getattr(page, "meta_description", None)
            if not meta:
                report.pages_without_meta += 1

        # Check for duplicate titles
        titles = {}
        for page in pages:
            title = getattr(page, "title", None)
            if title:
                titles.setdefault(title, []).append(
                    getattr(page, "url", "unknown")
                )

        for title, urls in titles.items():
            if len(urls) > 1:
                report.duplicate_titles.append(title)

        # Calculate overall SEO score (0-100)
        report.overall_score = self._calculate_score(report)

        return report

    def _calculate_score(self, report: SeoReport) -> int:
        """Calculate overall SEO score from 0 to 100."""
        if report.total_pages == 0:
            return 0

        score = 100.0
        total = report.total_pages

        # Penalty for missing alt tags (up to -20 points)
        alt_penalty = min(20, (report.missing_alt_count / total) * 20)
        score -= alt_penalty

        # Penalty for broken links (up to -25 points)
        if report.total_links > 0:
            broken_ratio = report.broken_link_count / report.total_links
            link_penalty = min(25, broken_ratio * 25)
            score -= link_penalty

        # Penalty for missing meta descriptions (up to -20 points)
        meta_penalty = min(20, (report.pages_without_meta / total) * 20)
        score -= meta_penalty

        # Penalty for duplicate titles (up to -15 points)
        dup_penalty = min(15, len(report.duplicate_titles) * 5)
        score -= dup_penalty

        return max(0, min(100, int(round(score))))
