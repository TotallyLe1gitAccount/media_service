import logging
from pathlib import Path
from typing import cast
from uuid import uuid4

from application.video_ports import (
    UploadSource,
    UploadValidator,
    VideoDetails,
    VideoFiles,
    VideoJobQueue,
    VideoProcessor,
    VideoRepository,
    VideoStorage,
)
from domain.video import VideoStatus
from exceptions.video import (
    DeletePermissionDeniedError,
    VideoNotFoundError,
    VideoNotReadyError,
)

logger = logging.getLogger(__name__)
PLAYBACK_URL_TTL_SECONDS = 900


class VideoService:
    def __init__(
        self,
        validator: UploadValidator,
        processor: VideoProcessor,
        files: VideoFiles,
        repo: VideoRepository,
        storage: VideoStorage,
    ):
        self.validator = validator
        self.processor = processor
        self.files = files
        self.repo = repo
        self.storage = storage

    async def upload_video(
        self, file: UploadSource, user_id: int, queue: VideoJobQueue
    ) -> VideoDetails:
        await self.validator.validate_size(file)
        await self.validator.validate_content(file)

        filename = cast(str, file.filename)
        raw_key = f"videos/{uuid4().hex}/raw{Path(filename).suffix.lower()}"
        temp_raw_path = await self.files.save_temp_file(file)
        try:
            info = await self.processor.probe(temp_raw_path)
            self.validator.validate_metadata(info)
            try:
                await self.storage.upload(temp_raw_path, raw_key)
                video_id = await self.repo.create_video(
                    filename=filename,
                    raw_key=raw_key,
                    owner_id=user_id,
                    status=VideoStatus.UPLOADED,
                )
            except Exception:
                try:
                    await self.repo.rollback()
                except Exception:
                    logger.exception("Failed to roll back upload transaction")
                try:
                    await self.storage.delete(raw_key)
                except Exception:
                    logger.exception("Failed to remove raw upload %s", raw_key)
                raise
        finally:
            try:
                self.files.remove_temp_file(temp_raw_path)
            except OSError:
                logger.exception("Failed to remove temporary upload")

        try:
            video = await self.repo.refresh_video(video_id)
            await queue.enqueue(video_id)
        except Exception:
            # The worker may already have the message if Redis lost its reply.
            try:
                await self.repo.rollback()
                await self.repo.update_status(
                    video_id, VideoStatus.UPLOADED, VideoStatus.FAILED
                )
            except Exception:
                logger.exception("Failed to mark unqueued video %s as failed", video_id)
            raise
        return video

    async def delete_video(self, video_id: int, user_id: int) -> None:
        video = await self.repo.get_video_for_deletion(video_id)
        if video is None:
            raise VideoNotFoundError()
        if user_id != video.owner_id:
            raise DeletePermissionDeniedError()

        await self.repo.delete_video(video_id)

    async def show_video(self, video_id: int) -> VideoDetails:
        video = await self.repo.get_video(video_id)
        if not video:
            raise VideoNotFoundError()
        return video

    async def show_videos(self) -> list[VideoDetails]:
        return await self.repo.get_videos()

    async def show_owned_videos(self, owner_id: int) -> list[VideoDetails]:
        return await self.repo.get_owned_videos(owner_id)

    async def _owned_processed_video(self, video_id: int, owner_id: int) -> VideoDetails:
        video = await self.repo.get_owned_video(video_id, owner_id)
        if video is None:
            raise VideoNotFoundError()
        if video.status != VideoStatus.PROCESSED:
            raise VideoNotReadyError()
        return video

    async def playback_url(self, video_id: int, owner_id: int) -> str:
        video = await self._owned_processed_video(video_id, owner_id)
        if not video.processed_key:
            raise VideoNotFoundError()
        return await self.storage.presign_get(
            video.processed_key, PLAYBACK_URL_TTL_SECONDS, "video/mp4"
        )

    async def thumbnail_url(self, video_id: int, owner_id: int) -> str:
        video = await self._owned_processed_video(video_id, owner_id)
        if not video.thumbnail_key:
            raise VideoNotFoundError()
        return await self.storage.presign_get(
            video.thumbnail_key, PLAYBACK_URL_TTL_SECONDS, "image/png"
        )
