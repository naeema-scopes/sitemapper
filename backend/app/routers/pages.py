from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models import CrawlJob, Page, User
from app.schemas import PageResponse

router = APIRouter(prefix="/crawl", tags=["pages"])


@router.get("/{job_id}/pages", response_model=list[PageResponse])
async def get_pages(
    job_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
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

    pages_result = await db.execute(
        select(Page)
        .where(Page.crawl_job_id == job_id)
        .order_by(Page.depth, Page.url)
        .limit(limit)
        .offset(offset)
    )
    return pages_result.scalars().all()


@router.get("/pages/{page_id}", response_model=PageResponse)
async def get_page(
    page_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Page).where(Page.id == page_id))
    page = result.scalar_one_or_none()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    # Verify ownership through crawl job
    job_result = await db.execute(
        select(CrawlJob).where(
            CrawlJob.id == page.crawl_job_id,
            CrawlJob.user_id == current_user.id,
        )
    )
    if not job_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Page not found")

    return page
