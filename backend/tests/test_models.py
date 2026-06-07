import pytest
import pytest_asyncio
from sqlalchemy import select

from app.models import CrawlJob, JobStatus, Link, Page, User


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
async def test_create_link(db_session):
    user = User(email="user4@example.com", hashed_password="hashedpw")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    job = CrawlJob(user_id=user.id, url="https://example.com")
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)

    source = Page(crawl_job_id=job.id, url="https://example.com", depth=0)
    db_session.add(source)
    await db_session.commit()
    await db_session.refresh(source)

    link = Link(
        crawl_job_id=job.id,
        source_page_id=source.id,
        target_url="https://example.com/about",
        is_internal=True,
    )
    db_session.add(link)
    await db_session.commit()
    await db_session.refresh(link)

    assert link.id is not None
    assert link.source_page_id == source.id
    assert link.is_internal is True
    assert link.is_broken is False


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
