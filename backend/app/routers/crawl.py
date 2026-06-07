from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models import CrawlJob, JobStatus, Link, Page, User
from app.schemas import (
    CrawlJobCreate,
    CrawlJobResponse,
    GraphData,
    GraphEdge,
    GraphNode,
    SeoReport,
)
from app.services.seo import SeoAnalyzer

router = APIRouter(prefix="/crawl", tags=["crawl"])


@router.post("", response_model=CrawlJobResponse, status_code=status.HTTP_201_CREATED)
async def create_crawl_job(
    data: CrawlJobCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = CrawlJob(
        user_id=current_user.id,
        url=str(data.url),
        max_depth=data.max_depth,
        status=JobStatus.PENDING,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Dispatch Celery task for async crawling
    try:
        from app.tasks import run_crawl
        run_crawl.delay(job.id, str(data.url), data.max_depth)
    except Exception:
        # If Celery/Redis is not available, job remains in pending state
        pass

    return job


@router.get("", response_model=list[CrawlJobResponse])
async def list_crawl_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(CrawlJob)
        .where(CrawlJob.user_id == current_user.id)
        .order_by(CrawlJob.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()


@router.get("/{job_id}", response_model=CrawlJobResponse)
async def get_crawl_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(CrawlJob).where(
            CrawlJob.id == job_id, CrawlJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")
    return job


@router.get("/{job_id}/graph", response_model=GraphData)
async def get_graph_data(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify job exists and belongs to user
    result = await db.execute(
        select(CrawlJob).where(
            CrawlJob.id == job_id, CrawlJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    # Get pages
    pages_result = await db.execute(
        select(Page).where(Page.crawl_job_id == job_id)
    )
    pages = pages_result.scalars().all()

    # Get links
    links_result = await db.execute(
        select(Link).where(Link.crawl_job_id == job_id)
    )
    links = links_result.scalars().all()

    # Build page URL to ID mapping
    page_url_to_id = {p.url: p.id for p in pages}

    # Count incoming links per page
    incoming_counts: dict[str, int] = {}
    for link in links:
        if link.target_page_id:
            incoming_counts[link.target_page_id] = (
                incoming_counts.get(link.target_page_id, 0) + 1
            )

    nodes = [
        GraphNode(
            id=p.id,
            url=p.url,
            title=p.title,
            depth=p.depth,
            status_code=p.status_code,
            incoming_links=incoming_counts.get(p.id, 0),
        )
        for p in pages
    ]

    edges = [
        GraphEdge(
            source=link.source_page_id,
            target=link.target_page_id or link.target_url,
            is_internal=link.is_internal,
        )
        for link in links
    ]

    return GraphData(nodes=nodes, edges=edges)


@router.get("/{job_id}/seo", response_model=SeoReport)
async def get_seo_report(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify job exists
    result = await db.execute(
        select(CrawlJob).where(
            CrawlJob.id == job_id, CrawlJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    # Get pages and links
    pages_result = await db.execute(
        select(Page).where(Page.crawl_job_id == job_id)
    )
    pages = pages_result.scalars().all()

    links_result = await db.execute(
        select(Link).where(Link.crawl_job_id == job_id)
    )
    links = links_result.scalars().all()

    analyzer = SeoAnalyzer()
    report = analyzer.analyze(pages, links)

    return SeoReport(
        missing_alt_count=report.missing_alt_count,
        broken_link_count=report.broken_link_count,
        pages_without_meta=report.pages_without_meta,
        duplicate_titles=report.duplicate_titles,
        overall_score=report.overall_score,
        total_pages=report.total_pages,
        total_links=report.total_links,
    )
