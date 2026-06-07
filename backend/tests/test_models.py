import pytest
import pytest_asyncio
from sqlalchemy import select

from app.models import CrawlJob, Entity, EntityType, JobStatus, Page, Relationship, RelationshipType, User


@pytest.mark.asyncio
async def test_create_user(db_session):
    user = User(email="user1@example.com", hashed_password="hashedpw")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    assert user.id is not None
    assert user.email == "user1@example.com"
    assert user.created_at is not None


@pytest.mark.asyncio
async def test_create_crawl_job(db_session):
    user = User(email="user2@example.com", hashed_password="hashedpw")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    job = CrawlJob(
        user_id=user.id,
        url="https://example.com",
        max_depth=3,
    )
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)

    assert job.id is not None
    assert job.status == JobStatus.PENDING
    assert job.pages_found == 0
    assert job.user_id == user.id


@pytest.mark.asyncio
async def test_create_page(db_session):
    user = User(email="user3@example.com", hashed_password="hashedpw")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    job = CrawlJob(user_id=user.id, url="https://example.com")
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)

    page = Page(
        crawl_job_id=job.id,
        url="https://example.com/page1",
        title="Page 1",
        status_code=200,
        depth=1,
        headings={"h1": ["Main Title"]},
        meta_description="A test page",
        word_count=150,
    )
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    assert page.id is not None
    assert page.crawl_job_id == job.id
    assert page.title == "Page 1"
    assert page.headings == {"h1": ["Main Title"]}


@pytest.mark.asyncio
async def test_create_entity(db_session):
    user = User(email="user4@example.com", hashed_password="hashedpw")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    job = CrawlJob(user_id=user.id, url="https://example.com")
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)

    page = Page(crawl_job_id=job.id, url="https://example.com", depth=0)
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    entity = Entity(
        page_id=page.id,
        crawl_job_id=job.id,
        entity_type=EntityType.FEATURE,
        name="Fast checkout",
        text="Fast checkout with one-click payments",
        confidence=0.85,
    )
    db_session.add(entity)
    await db_session.commit()
    await db_session.refresh(entity)

    assert entity.id is not None
    assert entity.page_id == page.id
    assert entity.entity_type == EntityType.FEATURE
    assert entity.name == "Fast checkout"
    assert entity.confidence == 0.85


@pytest.mark.asyncio
async def test_create_relationship(db_session):
    user = User(email="user5@example.com", hashed_password="hashedpw")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    job = CrawlJob(user_id=user.id, url="https://example.com")
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)

    page = Page(crawl_job_id=job.id, url="https://example.com", depth=0)
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    entity1 = Entity(
        page_id=page.id,
        crawl_job_id=job.id,
        entity_type=EntityType.FEATURE,
        name="Online Payments",
        text="Accept payments online",
        confidence=0.9,
    )
    entity2 = Entity(
        page_id=page.id,
        crawl_job_id=job.id,
        entity_type=EntityType.CTA,
        name="Get Started",
        text="Get Started Today",
        confidence=0.85,
    )
    db_session.add_all([entity1, entity2])
    await db_session.commit()
    await db_session.refresh(entity1)
    await db_session.refresh(entity2)

    relationship = Relationship(
        source_entity_id=entity2.id,
        target_entity_id=entity1.id,
        relationship_type=RelationshipType.SUPPORTS,
        crawl_job_id=job.id,
    )
    db_session.add(relationship)
    await db_session.commit()
    await db_session.refresh(relationship)

    assert relationship.id is not None
    assert relationship.source_entity_id == entity2.id
    assert relationship.target_entity_id == entity1.id
    assert relationship.relationship_type == RelationshipType.SUPPORTS


@pytest.mark.asyncio
async def test_schema_validation():
    from app.schemas import CrawlJobCreate

    # Valid
    job = CrawlJobCreate(url="https://example.com", max_depth=3)
    assert job.url == "https://example.com"
    assert job.max_depth == 3

    # Max depth out of range
    with pytest.raises(Exception):
        CrawlJobCreate(url="https://example.com", max_depth=20)

    # Default max_depth
    job2 = CrawlJobCreate(url="https://example.com")
    assert job2.max_depth == 3
