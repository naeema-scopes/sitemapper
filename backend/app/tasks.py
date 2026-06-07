import json
import logging
import os
import uuid
from datetime import datetime, timezone

from celery import Celery

logger = logging.getLogger(__name__)

# Create Celery app
celery_app = Celery("sitemapper")
celery_app.config_from_object("celeryconfig")


@celery_app.task(bind=True, name="app.tasks.run_crawl")
def run_crawl(self, job_id: str, url: str, max_depth: int):
    """
    Celery task to crawl a website.
    Uses synchronous SQLAlchemy sessions and httpx.Client.
    """
    from app.models import CrawlJob, JobStatus, Link, Page
    from app.services.crawler import CrawlerService
    from app.services.seo import SeoAnalyzer
    from app.sync_database import SyncSession

    session = SyncSession()

    try:
        # Update job status to running
        job = session.query(CrawlJob).filter(CrawlJob.id == job_id).first()
        if not job:
            logger.error(f"Job {job_id} not found")
            return

        job.status = JobStatus.RUNNING
        job.updated_at = datetime.now(timezone.utc)
        session.commit()

        # Publish status update
        _publish_progress(job_id, {"status": "running", "pages_found": 0, "current_url": url})

        # Run the crawler synchronously
        crawler = CrawlerService(rate_limit=1.0)

        def on_progress(count, current_url):
            _publish_progress(job_id, {
                "status": "running",
                "pages_found": count,
                "current_url": current_url,
            })

        pages_data, links_data = crawler.crawl_sync(url, max_depth, on_progress=on_progress)

        # Save pages to database
        page_url_to_id = {}
        for pd in pages_data:
            page = Page(
                id=str(uuid.uuid4()),
                crawl_job_id=job_id,
                url=pd.url,
                title=pd.title,
                status_code=pd.status_code,
                depth=pd.depth,
                headings=pd.headings,
                meta_description=pd.meta_description,
                has_alt_tags=pd.has_alt_tags,
                word_count=pd.word_count,
            )
            session.add(page)
            page_url_to_id[pd.url] = page.id

        session.flush()

        # Save links to database
        for ld in links_data:
            source_id = page_url_to_id.get(ld.source_url)
            if not source_id:
                continue

            link = Link(
                id=str(uuid.uuid4()),
                crawl_job_id=job_id,
                source_page_id=source_id,
                target_url=ld.target_url,
                target_page_id=page_url_to_id.get(ld.target_url),
                is_internal=ld.is_internal,
                is_broken=ld.is_broken,
            )
            session.add(link)

        # Run SEO analysis
        pages_list = session.query(Page).filter(Page.crawl_job_id == job_id).all()
        links_list = session.query(Link).filter(Link.crawl_job_id == job_id).all()
        analyzer = SeoAnalyzer()
        analyzer.analyze(pages_list, links_list)

        # Update job as completed
        job.status = JobStatus.COMPLETED
        job.pages_found = len(pages_data)
        job.updated_at = datetime.now(timezone.utc)
        session.commit()

        _publish_progress(job_id, {
            "status": "completed",
            "pages_found": len(pages_data),
        })

        logger.info(f"Crawl job {job_id} completed: {len(pages_data)} pages found")

    except Exception as e:
        logger.exception(f"Crawl job {job_id} failed: {e}")
        session.rollback()
        try:
            job = session.query(CrawlJob).filter(CrawlJob.id == job_id).first()
            if job:
                job.status = JobStatus.FAILED
                job.updated_at = datetime.now(timezone.utc)
                session.commit()
        except Exception:
            session.rollback()

        _publish_progress(job_id, {"status": "failed", "error": str(e)})

    finally:
        session.close()


def _publish_progress(job_id: str, data: dict):
    """Publish progress update via Redis pub/sub."""
    try:
        import redis

        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        r = redis.from_url(redis_url)
        r.publish(f"crawl:{job_id}", json.dumps(data))
    except Exception as e:
        logger.warning(f"Failed to publish progress: {e}")
