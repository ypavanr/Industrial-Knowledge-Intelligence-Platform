"""Points shared config at the docker-compose services' host-exposed ports
so tests can run from the host (outside any container) against `docker
compose up` infra."""
import os

os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("POSTGRES_PORT", "5433")
os.environ.setdefault("MINIO_ENDPOINT", "localhost:9000")
os.environ.setdefault("RABBITMQ_HOST", "localhost")
