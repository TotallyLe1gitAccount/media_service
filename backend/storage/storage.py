from __future__ import annotations

from typing import TYPE_CHECKING

import boto3
from botocore.config import Config

from config import get_settings
from storage.domain import Storage

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


class YandexStorage(Storage):
    def __init__(self):
        settings = get_settings()
        self.bucket_name = settings.s3_bucket_name
        self.client: S3Client = boto3.client(
            "s3",
            config=Config(
                connect_timeout=4, read_timeout=30, retries={"max_attempts": 2}
            ),
            endpoint_url=str(settings.s3_endpoint_url),
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key.get_secret_value(),
            aws_secret_access_key=settings.s3_secret_key.get_secret_value(),
        )

    def upload(self, file_path: str, key: str) -> None:
        self.client.upload_file(file_path, self.bucket_name, key)

    def download(self, key: str, destination: str) -> None:
        self.client.download_file(self.bucket_name, key, destination)

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket_name, Key=key)
