import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from app.core.config import settings
from app.api.routes import document, assistant
from app.database import engine, Base

# Setup basic logging config here (since main is entry point)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Initialize DB tables
Base.metadata.create_all(bind=engine)

# Ensure data directories exist
os.makedirs(settings.OUTPUTS_DIR, exist_ok=True)
os.makedirs(os.path.join(settings.OUTPUTS_DIR, "uploads"), exist_ok=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Industrial Knowledge Intelligence Platform - API Backend"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Update for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(document.router, prefix="/api/v1/documents", tags=["Documents"])
app.include_router(assistant.router, prefix="/api/v1/assistant", tags=["Assistant"])

@app.get("/health")
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
