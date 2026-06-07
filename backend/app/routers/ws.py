import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.auth import verify_token
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws/crawl/{job_id}")
async def websocket_crawl_progress(websocket: WebSocket, job_id: str):
    """
    WebSocket endpoint for real-time crawl progress.

    Authentication: Pass JWT token as query parameter: ?token=xxx
    On connect, sends current job state, then subscribes to Redis pub/sub for updates.
    """
    # Authenticate via query parameter
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing authentication token")
        return

    try:
        payload = verify_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4001, reason="Invalid token")
            return
    except Exception:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return

    await websocket.accept()

    try:
        # Send current job state snapshot
        await _send_current_state(websocket, job_id)

        # Subscribe to Redis pub/sub for real-time updates
        await _subscribe_to_updates(websocket, job_id)

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for job {job_id}")
    except Exception as e:
        logger.error(f"WebSocket error for job {job_id}: {e}")
        try:
            await websocket.close(code=1011, reason="Internal server error")
        except Exception:
            pass


async def _send_current_state(websocket: WebSocket, job_id: str):
    """Send current job state from the database."""
    try:
        from app.database import async_session
        from app.models import CrawlJob

        async with async_session() as session:
            result = await session.execute(
                select(CrawlJob).where(CrawlJob.id == job_id)
            )
            job = result.scalar_one_or_none()

            if job:
                await websocket.send_json({
                    "type": "state",
                    "status": job.status.value if hasattr(job.status, "value") else str(job.status),
                    "pages_found": job.pages_found,
                    "url": job.url,
                })
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": "Job not found",
                })
    except Exception as e:
        logger.warning(f"Failed to send current state: {e}")
        await websocket.send_json({
            "type": "state",
            "status": "unknown",
            "pages_found": 0,
        })


async def _subscribe_to_updates(websocket: WebSocket, job_id: str):
    """Subscribe to Redis pub/sub for crawl progress updates."""
    try:
        import redis.asyncio as aioredis

        r = aioredis.from_url(settings.REDIS_URL)
        pubsub = r.pubsub()
        await pubsub.subscribe(f"crawl:{job_id}")

        try:
            while True:
                message = await asyncio.wait_for(
                    pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0),
                    timeout=30.0,
                )

                if message and message["type"] == "message":
                    data = json.loads(message["data"])
                    await websocket.send_json({
                        "type": "progress",
                        **data,
                    })

                    # Close on completion or failure
                    if data.get("status") in ("completed", "failed"):
                        await websocket.close(code=1000)
                        return

                # Send heartbeat to detect disconnected clients
                try:
                    await websocket.send_json({"type": "heartbeat"})
                except Exception:
                    return

        finally:
            await pubsub.unsubscribe(f"crawl:{job_id}")
            await r.aclose()

    except ImportError:
        logger.warning("redis.asyncio not available, falling back to polling")
        await _poll_for_updates(websocket, job_id)
    except Exception as e:
        logger.warning(f"Redis pub/sub failed, falling back to polling: {e}")
        await _poll_for_updates(websocket, job_id)


async def _poll_for_updates(websocket: WebSocket, job_id: str):
    """Fallback: poll database for job status updates."""
    from app.database import async_session
    from app.models import CrawlJob

    last_status = None
    last_pages = 0

    while True:
        await asyncio.sleep(2)

        try:
            async with async_session() as session:
                result = await session.execute(
                    select(CrawlJob).where(CrawlJob.id == job_id)
                )
                job = result.scalar_one_or_none()

                if not job:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Job not found",
                    })
                    await websocket.close()
                    return

                status = job.status.value if hasattr(job.status, "value") else str(job.status)

                if status != last_status or job.pages_found != last_pages:
                    last_status = status
                    last_pages = job.pages_found

                    await websocket.send_json({
                        "type": "progress",
                        "status": status,
                        "pages_found": job.pages_found,
                    })

                if status in ("completed", "failed"):
                    await websocket.close(code=1000)
                    return

        except WebSocketDisconnect:
            return
        except Exception as e:
            logger.error(f"Polling error: {e}")
            await asyncio.sleep(5)
