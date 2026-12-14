from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from application.video import VideoService
from config import get_settings
from database.adapters import SqlAlchemyVideoRepository
from database.core import get_db
from database.repositories.video import VideoCRUD
from infrastructure.media.maintenance import FileService
from infrastructure.media.processor import FFmpegProcessor
from infrastructure.media.temp_files import VideoSaver
from infrastructure.media.validator import VideoValidator
from infrastructure.video_queue import RedisVideoQueue, create_redis_client
from infrastructure.video_storage import ThreadedVideoStorage
from storage.storage import YandexStorage


@lru_cache
def get_video_storage() -> ThreadedVideoStorage:
    return ThreadedVideoStorage(YandexStorage())


@lru_cache
def get_video_repo() -> VideoCRUD:
    return VideoCRUD()


async def get_video_job_queue() -> AsyncIterator[RedisVideoQueue]:
    async with create_redis_client(
        get_settings().redis_url.get_secret_value()
    ) as client:
        yield RedisVideoQueue(client)


def get_video_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    repo: Annotated[VideoCRUD, Depends(get_video_repo)],
    storage: Annotated[ThreadedVideoStorage, Depends(get_video_storage)],
) -> VideoService:
    return VideoService(
        validator=VideoValidator(),
        processor=FFmpegProcessor(),
        files=VideoSaver(),
        repo=SqlAlchemyVideoRepository(db, repo),
        storage=storage,
    )


def get_file_service(db: Annotated[AsyncSession, Depends(get_db)]) -> FileService:
    return FileService(db=db, repo=VideoCRUD(), directory="uploads")
