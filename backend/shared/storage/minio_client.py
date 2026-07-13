"""Thin wrapper around the MinIO S3-compatible client shared by all services."""
import io
import json
from functools import lru_cache
from typing import Any

from minio import Minio
from minio.deleteobjects import DeleteObject
from minio.error import S3Error

from shared.config import get_settings


class StorageClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.bucket = settings.minio_bucket
        self.client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    def upload_bytes(self, object_key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        self.client.put_object(
            self.bucket,
            object_key,
            data=io.BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return object_key

    def upload_json(self, object_key: str, payload: dict[str, Any]) -> str:
        data = json.dumps(payload, default=str).encode("utf-8")
        return self.upload_bytes(object_key, data, content_type="application/json")

    def download_bytes(self, object_key: str) -> bytes:
        response = self.client.get_object(self.bucket, object_key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def download_file(self, object_key: str, file_path: str) -> None:
        self.client.fget_object(self.bucket, object_key, file_path)

    def download_json(self, object_key: str) -> dict[str, Any]:
        return json.loads(self.download_bytes(object_key).decode("utf-8"))

    def clear_bucket(self) -> int:
        """Deletes every object in the bucket (originals + parsed JSON artifacts).
        Used by the "Clear Library" admin action — irreversible."""
        objects = self.client.list_objects(self.bucket, recursive=True)
        to_delete = [DeleteObject(obj.object_name) for obj in objects]
        if not to_delete:
            return 0
        errors = list(self.client.remove_objects(self.bucket, to_delete))
        for error in errors:
            raise RuntimeError(f"failed to delete object {error.object_name}: {error}")
        return len(to_delete)

    def exists(self, object_key: str) -> bool:
        try:
            self.client.stat_object(self.bucket, object_key)
            return True
        except S3Error as exc:
            if exc.code in ("NoSuchKey", "NoSuchObject"):
                return False
            raise


@lru_cache
def get_storage_client() -> StorageClient:
    return StorageClient()
