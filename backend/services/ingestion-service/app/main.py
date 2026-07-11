from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from shared.config import get_settings
from shared.db import init_db
from shared.logging import configure_logging, get_logger

configure_logging(service_name="ingestion-service", level=get_settings().log_level)
logger = get_logger(__name__)

from app.api.routes import router  # noqa: E402


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    logger.info("ingestion_service.started")
    yield


app = FastAPI(
    title="Ingestion Service",
    version="0.1.0",
    description="Accepts uploads (files, folders, ZIPs), stores originals in MinIO, "
    "records them in Postgres, and publishes document.uploaded events.",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "ingestion-service"}


app.include_router(router)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
