"""Shared environment-driven configuration for all backend services."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres
    postgres_user: str = "ikip"
    postgres_password: str = "ikip"
    postgres_db: str = "ikip"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    # MinIO / S3
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "documents"
    minio_secure: bool = False

    # RabbitMQ
    rabbitmq_host: str = "rabbitmq"
    rabbitmq_port: int = 5672
    rabbitmq_user: str = "ikip"
    rabbitmq_password: str = "ikip"
    rabbitmq_vhost: str = "/"

    # Ingestion limits
    max_upload_size_bytes: int = 200 * 1024 * 1024  # 200MB
    max_zip_recursion_depth: int = 5

    # LLM providers (used from Step 4 onward)
    llm_provider: str = "anthropic"  # anthropic | openai | ollama
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "llama3.1"

    # OCR
    ocr_engine: str = "tesseract"

    # Logging
    log_level: str = "INFO"
    service_name: str = "service"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def rabbitmq_url(self) -> str:
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}/{self.rabbitmq_vhost.strip('/')  or '%2f'}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
