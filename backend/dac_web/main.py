import os
import asyncio
import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from dac_web.config import settings, setup_logging
from dac_web.db import connection
from dac_web.db.connection import init_pool, close_pool
from dac_web.db.schema import ensure_schema

from dac_web.api.rev_proxy import router as rev_router
from dac_web.api.handler import router as api_router, user_manager
from dac_web.app.handler import router as app_doc_router
from dac_web.webagg_starlette import app as mpl_app

logger = logging.getLogger("dac_web")

_cleanup_task: asyncio.Task | None = None
_resource_task: asyncio.Task | None = None

async def lifespan(app: FastAPI):
    global _cleanup_task, _resource_task
    setup_logging()
    await init_pool()
    if connection.pool is not None:
        try:
            async with connection.pool.acquire() as conn:
                await ensure_schema(conn)
        except Exception as exc:
            logger.warning("Could not ensure database schema: %s", exc)
    from dac_web.import_replace.discovery import discover_rules
    discover_rules()
    _cleanup_task = asyncio.create_task(user_manager._cleanup_orphans())
    _resource_task = asyncio.create_task(user_manager._collect_resources())
    yield
    if _cleanup_task:
        _cleanup_task.cancel()
    if _resource_task:
        _resource_task.cancel()
    await close_pool()

tags_metadata = [
    {"name": "API", "description": "For session creating and terminating."},
    {"name": "APP", "description": "For data/action/context manipulation."},
]

app = FastAPI(
    title="DAC_web API",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

app.include_router(api_router, prefix="/api", tags=["API"])
app.mount("/api/mpl", mpl_app)  # for static files only, disk cache possible
app.include_router(rev_router, prefix="/app", include_in_schema=False)
app.include_router(
    app_doc_router, prefix="/app", tags=["APP"]
)  # for /docs purpose only, and seems the /app routing is overshadowed by rev_router (๑•̀ㅂ•́)و✧

FRONTEND_DIST = settings.frontend_dist
if FRONTEND_DIST and os.path.isdir(FRONTEND_DIST):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIST), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))


def main():
    import uvicorn

    uvicorn.run("dac_web.main:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
