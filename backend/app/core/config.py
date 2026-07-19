import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Industrial Knowledge Intelligence Platform Backend"
    
    # Docling & Qwen endpoints from Colab (Set in .env)
    DOCLING_API_URL: str = ""
    QWEN_API_URL: str = ""
    
    # Paths
    PROJECT_ROOT: str = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    OUTPUTS_DIR: str = os.path.join(PROJECT_ROOT, "outputs")
    LOGS_DIR: str = os.path.join(PROJECT_ROOT, "logs")
    
    # Database
    DATABASE_URL: str = f"sqlite:///{os.path.join(PROJECT_ROOT, 'pipeline.db')}"

    # Secrets (Will be overridden by .env or environment variables)
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"
    
    # Pipeline configurations
    TEXT_CHUNK_SIZE: int = 500
    TEXT_CHUNK_OVERLAP: int = 50

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

# Ensure directories exist
os.makedirs(settings.OUTPUTS_DIR, exist_ok=True)
os.makedirs(settings.LOGS_DIR, exist_ok=True)
