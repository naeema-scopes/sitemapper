from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models import CrawlJob, Entity, JobStatus, Page, Relationship, User
from app.schemas import (
    CrawlJobCreate,
    CrawlJobResponse,
    EntityResponse,
    GraphData,
    GraphEdge,
    GraphNode,
    RelationshipResponse,
)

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


@router.get("/{job_id}/entities", response_model=list[EntityResponse])
async def get_entities(
    job_id: str,
    type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all entities for a crawl job, optionally filtered by type."""
    # Verify job exists and belongs to user
    result = await db.execute(
        select(CrawlJob).where(
            CrawlJob.id == job_id, CrawlJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    query = select(Entity).where(Entity.crawl_job_id == job_id)
    if type:
        query = query.where(Entity.entity_type == type)

    query = query.order_by(Entity.created_at).limit(limit).offset(offset)
    entities_result = await db.execute(query)
    return entities_result.scalars().all()


@router.get("/{job_id}/relationships", response_model=list[RelationshipResponse])
async def get_relationships(
    job_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all relationships for a crawl job."""
    # Verify job exists and belongs to user
    result = await db.execute(
        select(CrawlJob).where(
            CrawlJob.id == job_id, CrawlJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    query = (
        select(Relationship)
        .where(Relationship.crawl_job_id == job_id)
        .order_by(Relationship.created_at)
        .limit(limit)
        .offset(offset)
    )
    rels_result = await db.execute(query)
    return rels_result.scalars().all()


@router.get("/{job_id}/graph", response_model=GraphData)
async def get_graph_data(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get entity graph data with nodes (entities) and edges (relationships)."""
    # Verify job exists and belongs to user
    result = await db.execute(
        select(CrawlJob).where(
            CrawlJob.id == job_id, CrawlJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    # Get entities with their page URLs
    entities_result = await db.execute(
        select(Entity, Page.url)
        .join(Page, Entity.page_id == Page.id)
        .where(Entity.crawl_job_id == job_id)
    )
    entity_rows = entities_result.all()

    # Get relationships
    rels_result = await db.execute(
        select(Relationship).where(Relationship.crawl_job_id == job_id)
    )
    relationships = rels_result.scalars().all()

    nodes = [
        GraphNode(
            id=entity.id,
            name=entity.name,
            entity_type=entity.entity_type.value if hasattr(entity.entity_type, 'value') else entity.entity_type,
            text=entity.text,
            page_url=page_url,
            confidence=entity.confidence,
        )
        for entity, page_url in entity_rows
    ]

    edges = [
        GraphEdge(
            source=rel.source_entity_id,
            target=rel.target_entity_id,
            relationship_type=rel.relationship_type.value if hasattr(rel.relationship_type, 'value') else rel.relationship_type,
        )
        for rel in relationships
    ]

    return GraphData(nodes=nodes, edges=edges)
