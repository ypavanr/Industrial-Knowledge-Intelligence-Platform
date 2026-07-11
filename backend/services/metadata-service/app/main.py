from fastapi import FastAPI

from shared.config import get_settings
from shared.logging import configure_logging, get_logger
from shared.worker import run_worker_service

configure_logging(service_name="metadata-service", level=get_settings().log_level)
logger = get_logger(__name__)

from app.api.routes import router  # noqa: E402
from app.consumer import start_consuming  # noqa: E402

app = FastAPI(
    title="Metadata Extraction Service",
    version="0.1.0",
    description="Consumes document.classified, extracts structured metadata via a pluggable LLM "
    "provider, and publishes document.metadata_extracted — the end of Phase 1.",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "metadata-service"}


app.include_router(router)


if __name__ == "__main__":
    run_worker_service(app, start_consuming)
