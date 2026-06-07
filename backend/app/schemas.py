from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


# Auth schemas
class UserCreate(BaseModel):
    email: str
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Crawl Job schemas
class CrawlJobCreate(BaseModel):
    url: str
    max_depth: int = Field(default=3, ge=1, le=10)


class CrawlJobResponse(BaseModel):
    id: str
    user_id: str
    url: str
    status: str
    max_depth: int
    pages_found: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# Page schemas
class PageResponse(BaseModel):
    id: str
    crawl_job_id: str
    url: str
    title: str | None
    status_code: int | None
    depth: int
    headings: dict | None
    meta_description: str | None
    has_alt_tags: bool
    word_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


# Link schemas
class LinkResponse(BaseModel):
    id: str
    crawl_job_id: str
    source_page_id: str
    target_url: str
    target_page_id: str | None
    is_internal: bool
    is_broken: bool

    model_config = {"from_attributes": True}


# Graph schemas
class GraphNode(BaseModel):
    id: str
    url: str
    title: str | None
    depth: int
    status_code: int | None = None
    incoming_links: int = 0


class GraphEdge(BaseModel):
    source: str
    target: str
    is_internal: bool


class GraphData(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


# SEO schemas
class SeoReport(BaseModel):
    missing_alt_count: int = 0
    broken_link_count: int = 0
    pages_without_meta: int = 0
    duplicate_titles: list[str] = []
    overall_score: int = 0
    total_pages: int = 0
    total_links: int = 0


# Pagination
class PaginatedResponse(BaseModel):
    items: list
    total: int
    limit: int
    offset: int
