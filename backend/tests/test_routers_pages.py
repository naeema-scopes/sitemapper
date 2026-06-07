import pytest
import pytest_asyncio

from app.models import CrawlJob, JobStatus, Page


@pytest.mark.asyncio
async def test_get_pages(client, auth_token, test_crawl_job, db_session):
    # Add pages
    for i in range(3):
        page = Page(
            crawl_job_id=test_crawl_job.id,
            url=f"https://example.com/page{i}",
            title=f"Page {i}",
            status_code=200,
            depth=i,
        )
        db_session.add(page)
    await db_session.commit()

    response = await client.get(
        f"/crawl/{test_crawl_job.id}/pages",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3


@pytest.mark.asyncio
async def test_get_pages_pagination(client, auth_token, test_crawl_job, db_session):
    for i in range(5):
        page = Page(
            crawl_job_id=test_crawl_job.id,
            url=f"https://example.com/p{i}",
            title=f"P {i}",
            status_code=200,
            depth=0,
        )
        db_session.add(page)
    await db_session.commit()

    response = await client.get(
        f"/crawl/{test_crawl_job.id}/pages?limit=2&offset=0",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_get_pages_not_found(client, auth_token):
    response = await client.get(
        "/crawl/nonexistent/pages",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 404
