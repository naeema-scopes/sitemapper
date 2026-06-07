import pytest
import pytest_asyncio

from app.models import CrawlJob, Entity, EntityType, JobStatus, Page, Relationship, RelationshipType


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
async def test_get_entities(client, auth_token, test_crawl_job, db_session):
    # Add a page and entities
    page = Page(
        crawl_job_id=test_crawl_job.id,
        url="https://example.com",
        title="Home",
        status_code=200,
        depth=0,
    )
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    entity1 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.FEATURE,
        name="Online Payments",
        text="Accept payments online",
        confidence=0.9,
    )
    entity2 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.CTA,
        name="Get Started",
        text="Get Started Today",
        confidence=0.85,
    )
    db_session.add_all([entity1, entity2])
    await db_session.commit()

    response = await client.get(
        f"/crawl/{test_crawl_job.id}/entities",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_get_entities_filter_by_type(client, auth_token, test_crawl_job, db_session):
    page = Page(
        crawl_job_id=test_crawl_job.id,
        url="https://example.com",
        title="Home",
        status_code=200,
        depth=0,
    )
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    entity1 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.FEATURE,
        name="Online Payments",
        text="Accept payments online",
        confidence=0.9,
    )
    entity2 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.CTA,
        name="Get Started",
        text="Get Started Today",
        confidence=0.85,
    )
    db_session.add_all([entity1, entity2])
    await db_session.commit()

    response = await client.get(
        f"/crawl/{test_crawl_job.id}/entities?type=feature",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["entity_type"] == "feature"


@pytest.mark.asyncio
async def test_get_relationships(client, auth_token, test_crawl_job, db_session):
    page = Page(
        crawl_job_id=test_crawl_job.id,
        url="https://example.com",
        title="Home",
        status_code=200,
        depth=0,
    )
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    entity1 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.FEATURE,
        name="Online Payments",
        text="Accept payments online",
        confidence=0.9,
    )
    entity2 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.CTA,
        name="Get Started",
        text="Get Started Today",
        confidence=0.85,
    )
    db_session.add_all([entity1, entity2])
    await db_session.commit()
    await db_session.refresh(entity1)
    await db_session.refresh(entity2)

    rel = Relationship(
        source_entity_id=entity2.id,
        target_entity_id=entity1.id,
        relationship_type=RelationshipType.SUPPORTS,
        crawl_job_id=test_crawl_job.id,
    )
    db_session.add(rel)
    await db_session.commit()

    response = await client.get(
        f"/crawl/{test_crawl_job.id}/relationships",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["relationship_type"] == "supports"


@pytest.mark.asyncio
async def test_get_graph_data(client, auth_token, test_crawl_job, db_session):
    page = Page(
        crawl_job_id=test_crawl_job.id,
        url="https://example.com",
        title="Home",
        status_code=200,
        depth=0,
    )
    db_session.add(page)
    await db_session.commit()
    await db_session.refresh(page)

    entity1 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.FEATURE,
        name="Online Payments",
        text="Accept payments online",
        confidence=0.9,
    )
    entity2 = Entity(
        page_id=page.id,
        crawl_job_id=test_crawl_job.id,
        entity_type=EntityType.CTA,
        name="Get Started",
        text="Get Started Today",
        confidence=0.85,
    )
    db_session.add_all([entity1, entity2])
    await db_session.commit()
    await db_session.refresh(entity1)
    await db_session.refresh(entity2)

    rel = Relationship(
        source_entity_id=entity2.id,
        target_entity_id=entity1.id,
        relationship_type=RelationshipType.SUPPORTS,
        crawl_job_id=test_crawl_job.id,
    )
    db_session.add(rel)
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
    # Verify node structure
    node = data["nodes"][0]
    assert "name" in node
    assert "entity_type" in node
    assert "text" in node
    assert "page_url" in node
    assert "confidence" in node
    # Verify edge structure
    edge = data["edges"][0]
    assert "source" in edge
    assert "target" in edge
    assert "relationship_type" in edge
