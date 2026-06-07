import pytest
import pytest_asyncio

from app.models import CrawlJob, JobStatus, Link, Page


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_create_crawl_job(client, auth_token):
    response = await client.post(
        "/crawl",
        json={"url": "https://example.com", "max_depth": 2},
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["url"] == "https://example.com"
    assert data["max_depth"] == 2
    assert data["status"] == "pending"
    assert "id" in data


@pytest.mark.asyncio
async def test_create_crawl_job_unauthorized(client):
    response = await client.post(
        "/crawl",
        json={"url": "https://example.com", "max_depth": 2},
    )
    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_get_crawl_job(client, auth_token, test_crawl_job):
    response = await client.get(
        f"/crawl/{test_crawl_job.id}",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_crawl_job.id
    assert data["url"] == "https://example.com"


@pytest.mark.asyncio
async def test_get_crawl_job_not_found(client, auth_token):
    response = await client.get(
        "/crawl/nonexistent-id",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_crawl_jobs(client, auth_token, test_crawl_job):
    response = await client.get(
        "/crawl",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(j["id"] == test_crawl_job.id for j in data)


@pytest.mark.asyncio
async def test_get_graph_data(client, auth_token, test_crawl_job, db_session):
    # Add pages and links
    page1 = Page(
        crawl_job_id=test_crawl_job.id,
        url="https://example.com",
        title="Home",
        status_code=200,
        depth=0,
    )
    page2 = Page(
        crawl_job_id=test_crawl_job.id,
        url="https://example.com/about",
        title="About",
        status_code=200,
        depth=1,
    )
    db_session.add_all([page1, page2])
    await db_session.commit()
    await db_session.refresh(page1)
    await db_session.refresh(page2)

    link = Link(
        crawl_job_id=test_crawl_job.id,
        source_page_id=page1.id,
        target_url="https://example.com/about",
        target_page_id=page2.id,
        is_internal=True,
    )
    db_session.add(link)
    await db_session.commit()

    response = await client.get(
        f"/crawl/{test_crawl_job.id}/graph",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) == 2
    assert len(data["edges"]) == 1


@pytest.mark.asyncio
async def test_get_seo_report(client, auth_token, test_crawl_job, db_session):
    # Add a page without meta
    page = Page(
        crawl_job_id=test_crawl_job.id,
        url="https://example.com",
        title="Home",
        status_code=200,
        depth=0,
        meta_description=None,
        has_alt_tags=False,
    )
    db_session.add(page)
    await db_session.commit()

    response = await client.get(
        f"/crawl/{test_crawl_job.id}/seo",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "overall_score" in data
    assert "missing_alt_count" in data
    assert data["pages_without_meta"] >= 1
    assert data["missing_alt_count"] >= 1
