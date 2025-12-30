"""
Pharma AI - Storage Service
"""
import io
import hashlib
from typing import Optional, BinaryIO
from uuid import uuid4

from minio import Minio
from minio.error import S3Error

from ..config import get_settings

settings = get_settings()


class StorageService:
    """Service for object storage operations (MinIO/S3)."""
    
    def __init__(self):
        self.client = Minio(
            settings.storage_endpoint,
            access_key=settings.storage_access_key,
            secret_key=settings.storage_secret_key,
            secure=settings.storage_use_ssl,
        )
        self.bucket = settings.storage_bucket
    
    async def ensure_bucket(self):
        """Ensure storage bucket exists."""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
        except S3Error as e:
            raise Exception(f"Failed to create bucket: {e}")
    
    def upload_image(
        self,
        file_data: bytes,
        filename: str,
        content_type: str = "image/jpeg",
    ) -> str:
        """
        Upload image to storage.
        
        Returns:
            Object key (path) in storage
        """
        # Generate unique key
        file_hash = hashlib.md5(file_data).hexdigest()[:8]
        ext = filename.split(".")[-1] if "." in filename else "jpg"
        object_key = f"images/{uuid4().hex[:8]}_{file_hash}.{ext}"
        
        # Upload to MinIO
        data = io.BytesIO(file_data)
        self.client.put_object(
            self.bucket,
            object_key,
            data,
            length=len(file_data),
            content_type=content_type,
        )
        
        return object_key
    
    def get_image_url(self, object_key: str, expires_hours: int = 24) -> str:
        """Get presigned URL for image access."""
        from datetime import timedelta
        
        url = self.client.presigned_get_object(
            self.bucket,
            object_key,
            expires=timedelta(hours=expires_hours),
        )
        return url
    
    def download_image(self, object_key: str) -> bytes:
        """Download image from storage."""
        response = self.client.get_object(self.bucket, object_key)
        data = response.read()
        response.close()
        return data
    
    def delete_image(self, object_key: str):
        """Delete image from storage."""
        self.client.remove_object(self.bucket, object_key)
    
    def list_images(self, prefix: str = "images/") -> list:
        """List images in storage."""
        objects = self.client.list_objects(self.bucket, prefix=prefix)
        return [obj.object_name for obj in objects]


# Singleton instance
_storage_service: Optional[StorageService] = None


def get_storage_service() -> StorageService:
    """Get storage service singleton."""
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service
