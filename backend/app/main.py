from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, crawl, pages, ws

app = FastAPI(
    title="SiteMapper API",
    description="Web crawler with interactive relational graph dashboard",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(crawl.router)
app.include_router(pages.router)
app.include_router(ws.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
