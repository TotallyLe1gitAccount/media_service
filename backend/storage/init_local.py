"""Initialize only the isolated Compose bucket."""

import time

from botocore.exceptions import ClientError, EndpointConnectionError

from config import get_settings
from storage.storage import YandexStorage


def initialize():
    if get_settings().s3_endpoint_url.host != "minio":
        raise RuntimeError("Expected the local MinIO endpoint")
    storage = YandexStorage()
    for attempt in range(20):
        try:
            storage.client.head_bucket(Bucket=storage.bucket_name)
            return
        except ClientError as exc:
            if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
            storage.client.create_bucket(Bucket=storage.bucket_name)
            return
        except EndpointConnectionError:
            if attempt == 19:
                raise
            time.sleep(1)


if __name__ == "__main__":
    initialize()
