"""API Gateway: single public entrypoint for the frontend.

Thin reverse proxy today (routes upload/document/status endpoints to the
ingestion-service). Future services (chunking/embeddings/RAG query) get
their own routes added here without the frontend needing to know about
internal service topology.
"""
import os

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from shared.logging import configure_logging, get_logger

configure_logging(service_name="gateway")
logger = get_logger(__name__)

INGESTION_SERVICE_URL = os.environ.get("INGESTION_SERVICE_URL", "http://ingestion-service:8000")

app = FastAPI(title="API Gateway", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "gateway"}


_PROXIED_PREFIXES = ("/upload", "/documents", "/document/", "/status/")


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy(path: str, request: Request) -> Response:
    full_path = f"/{path}"
    if not full_path.startswith(_PROXIED_PREFIXES):
        raise HTTPException(status_code=404, detail="not found")

    url = f"{INGESTION_SERVICE_URL}{full_path}"
    body = await request.body()

    async with httpx.AsyncClient(timeout=120) as client:
        try:
            upstream_response = await client.request(
                request.method,
                url,
                params=request.query_params,
                headers={k: v for k, v in request.headers.items() if k.lower() not in ("host", "content-length")},
                content=body,
            )
        except httpx.ConnectError as exc:
            logger.error("gateway.upstream_unreachable", url=url, error=str(exc))
            raise HTTPException(status_code=503, detail="ingestion service unavailable") from exc

    return Response(
        content=upstream_response.content,
        status_code=upstream_response.status_code,
        headers={k: v for k, v in upstream_response.headers.items() if k.lower() not in ("content-length", "transfer-encoding", "content-encoding")},
        media_type=upstream_response.headers.get("content-type"),
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
