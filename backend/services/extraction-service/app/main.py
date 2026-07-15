from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI
import threading

from shared.db import init_db
from shared.logging import get_logger
from app.consumer import start_consuming

logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB (creates tables if they don't exist)
    init_db()

    # Start RabbitMQ consumer in a background thread
    consumer_thread = threading.Thread(target=start_consuming, daemon=True)
    consumer_thread.start()

    yield

    # Clean up (if necessary)
    pass

app = FastAPI(title="Extraction Service", lifespan=lifespan)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "extraction-service"}

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
