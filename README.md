# SiteMapper

A full-stack web crawler with an interactive relational graph dashboard for visualizing website structure and analyzing SEO performance.

*This is a portfolio project built to demonstrate fullstack engineering skills across Python, React, async task processing, data visualization, and API design.*

## About

This project demonstrates skills in web crawling, data extraction, and relational graph visualization that I developed throughout my career. It is an entirely independent implementation with no proprietary code.

## Tech Stack

**Backend:** Python, FastAPI, Celery, Redis, PostgreSQL, SQLAlchemy, BeautifulSoup, JWT Auth

**Frontend:** React, TypeScript, D3.js, TailwindCSS, Vite

**Infrastructure:** Docker, Docker Compose, Nginx

## Features

- Crawl any website with configurable depth (BFS traversal)
- Interactive force-directed graph visualization (D3.js)
- Hierarchical tree sitemap view
- SEO analysis with scoring (alt tags, meta descriptions, broken links, duplicate titles)
- Real-time crawl progress via WebSocket
- JWT authentication
- Async task processing with Celery + Redis
- Responsive UI with TailwindCSS

## Getting Started

### Prerequisites

- Docker and Docker Compose
- (Optional) Python 3.12+ and Node.js 20+ for local development

### Quick Start with Docker

```bash
# Clone the repository
git clone https://github.com/naeema-scopes/sitemapper.git
cd sitemapper

# Copy environment file
cp .env.example .env

# Start all services
docker compose up --build
```

The application will be available at:
- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs

### Local Development

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Running Tests

**Backend:**
```bash
cd backend
pytest -v
```

**Frontend:**
```bash
cd frontend
npm test
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL async connection string | `postgresql+asyncpg://sitemapper:sitemapper@localhost:5432/sitemapper` |
| `SYNC_DATABASE_URL` | PostgreSQL sync connection string | `postgresql+psycopg2://sitemapper:sitemapper@localhost:5432/sitemapper` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `JWT_SECRET` | Secret key for JWT tokens | `change-me-in-production` |
| `VITE_API_URL` | Backend API URL (frontend) | `http://localhost:8000` |
| `VITE_WS_URL` | WebSocket URL (frontend) | `ws://localhost:8000` |

## Architecture

```
Browser  -->  React (Vite)  -->  FastAPI  -->  PostgreSQL
                                   |
                                   v
                            Celery Worker  -->  Redis (broker)
                                   |
                                   v
                            Web Crawler (httpx + BeautifulSoup)
```

1. User submits a URL through the React frontend
2. FastAPI creates a crawl job and dispatches it to a Celery worker
3. The worker crawls the site using BFS traversal, extracting metadata and links
4. Progress is broadcast in real-time via Redis pub/sub and WebSocket
5. Results are stored in PostgreSQL and visualized as an interactive graph

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/register` | Register a new user |
| `POST` | `/auth/login` | Login and get JWT token |
| `POST` | `/crawl` | Start a new crawl job |
| `GET` | `/crawl` | List crawl jobs |
| `GET` | `/crawl/{id}` | Get crawl job details |
| `GET` | `/crawl/{id}/pages` | Get pages for a crawl job |
| `GET` | `/crawl/{id}/graph` | Get graph data (nodes + edges) |
| `GET` | `/crawl/{id}/seo` | Get SEO analysis report |
| `WS` | `/ws/crawl/{id}` | Real-time crawl progress |
| `GET` | `/health` | Health check |

## License

MIT
