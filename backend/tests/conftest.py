import os

import pytest
import pytest_asyncio
from sqlalchemy import create_engine, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Use SQLite for testing
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test.db"
os.environ["SYNC_DATABASE_URL"] = "sqlite:///test.db"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["JWT_SECRET"] = "test-secret-key"

import bcrypt
from httpx import ASGITransport, AsyncClient

from app.database import Base, get_db
from app.main import app
from app.models import CrawlJob, Entity, EntityType, JobStatus, Page, Relationship, RelationshipType, User


# Async engine for tests
test_engine = create_async_engine(
    "sqlite+aiosqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestAsyncSession = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)

# Sync engine for tests
test_sync_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSyncSession = sessionmaker(bind=test_sync_engine)


# Enable foreign keys for SQLite
@event.listens_for(test_sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest_asyncio.fixture(scope="function")
async def db_session():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestAsyncSession() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session):
    pw_hash = bcrypt.hashpw(b"testpassword123", bcrypt.gensalt()).decode("utf-8")
    user = User(
        email="test@example.com",
        hashed_password=pw_hash,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_crawl_job(db_session, test_user):
    job = CrawlJob(
        user_id=test_user.id,
        url="https://example.com",
        status=JobStatus.COMPLETED,
        max_depth=3,
        pages_found=5,
    )
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)
    return job


@pytest_asyncio.fixture
async def auth_token(test_user):
    from app.auth import create_token

    return create_token(test_user.id)
