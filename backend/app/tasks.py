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
    Celery task to crawl a website and extract content entities.
    Uses synchronous SQLAlchemy sessions and httpx.Client.
    """
    from app.models import CrawlJob, Entity, EntityType, JobStatus, Page, Relationship, RelationshipType
    from app.services.crawler import CrawlerService
    from app.services.extractor import EntityExtractor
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

        # Save pages to database (store HTML content for entity extraction)
        page_url_to_id = {}
        page_objects = []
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
            page_objects.append((page, pd))

        session.flush()

        # Run entity extraction on each page
        extractor = EntityExtractor()

        for page, pd in page_objects:
            if not hasattr(pd, '_html') or not pd._html:
                continue

            extracted_entities, extracted_relationships = extractor.extract(
                pd._html, pd.url, pd.title
            )

            # Save entities
            entity_ids = []
            for ext_entity in extracted_entities:
                entity = Entity(
                    id=str(uuid.uuid4()),
                    page_id=page.id,
                    crawl_job_id=job_id,
                    entity_type=EntityType(ext_entity.entity_type),
                    name=ext_entity.name,
                    text=ext_entity.text,
                    confidence=ext_entity.confidence,
                )
                session.add(entity)
                entity_ids.append(entity.id)

            session.flush()

            # Save relationships
            for ext_rel in extracted_relationships:
                if ext_rel.source_index < len(entity_ids) and ext_rel.target_index < len(entity_ids):
                    relationship = Relationship(
                        id=str(uuid.uuid4()),
                        source_entity_id=entity_ids[ext_rel.source_index],
                        target_entity_id=entity_ids[ext_rel.target_index],
                        relationship_type=RelationshipType(ext_rel.relationship_type),
                        crawl_job_id=job_id,
                    )
                    session.add(relationship)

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
