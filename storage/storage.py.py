import boto3
from mypy_boto3_s3 import S3Client
from storage.domain import Storage
from config import settings


class YandexStorage:
    def __init__(self):
        self.client: S3Client = boto3.client(
            "s3",
            endpoint_url = settings.s3_endpoint_url,
            region_name = settings.s3_region,
            aws_access_key_id = settings.s3_access_key,
            aws_secret_key_id = settings.s3_secret_key
        )

    def upload(self, file_path: str, key: str) -> None:
        self.client.upload_file(
            file_path,
            settings.s3_bucket_name,
            key
        )

    def download(self, key: str, destination: str) -> None:
        self.client.download_file(
            settings.s3_bucket_name,
            key,
            destination
        )

    def delete(self, key: str) -> None:
        self.client.delete_object(
            Bucket=settings.s3_bucket_name,
            Key=key
        )

    def exists(self, key: str) -> bool:
        pass

    
    def get_metadata(self, key: str) -> dict:
        pass
