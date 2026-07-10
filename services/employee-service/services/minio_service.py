"""MinIO object storage service."""
import os
from io import BytesIO
from minio import Minio
from minio.error import S3Error
import structlog

logger = structlog.get_logger()

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "minio:9010")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() == "true"


class MinIOService:
    def __init__(self):
        self.client = Minio(
            MINIO_ENDPOINT,
            access_key=MINIO_ACCESS_KEY,
            secret_key=MINIO_SECRET_KEY,
            secure=MINIO_SECURE,
        )

    async def upload_file(
        self, bucket: str, key: str, data: bytes, content_type: str
    ) -> str:
        """Upload bytes to MinIO and return the object URL."""
        try:
            # Ensure bucket exists
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)

            self.client.put_object(
                bucket_name=bucket,
                object_name=key,
                data=BytesIO(data),
                length=len(data),
                content_type=content_type,
            )
            url = f"http://{MINIO_ENDPOINT}/{bucket}/{key}"
            logger.info("File uploaded to MinIO", bucket=bucket, key=key)
            return url
        except S3Error as e:
            logger.error("MinIO upload failed", error=str(e))
            raise

    async def get_presigned_url(self, bucket: str, key: str, expiry_hours: int = 24) -> str:
        """Generate a presigned URL for temporary file access."""
        from datetime import timedelta
        url = self.client.presigned_get_object(
            bucket_name=bucket,
            object_name=key,
            expires=timedelta(hours=expiry_hours),
        )
        return url
