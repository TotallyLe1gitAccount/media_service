import logging
from collections.abc import Iterable
from pathlib import Path
from typing import cast
from uuid import uuid4

from application.video_ports import (
    UploadSource,
    UploadValidator,
    VideoDetails,
    VideoFiles,
    VideoProcessor,
    VideoRepository,
    VideoStorage,
)
from domain.video import VideoStatus, can_transition
from exceptions.video import (
    DeletePermissionDeniedError,
    InvalidStatusTransition,
    VideoNotFoundError,
)

logger = logging.getLogger(__name__)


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

    async def _transition(
        self, video_id: int, source: VideoStatus, destination: VideoStatus
    ) -> VideoStatus:
        if not can_transition(source, destination):
            raise InvalidStatusTransition()

        if not await self.repo.update_status(video_id, source, destination):
            raise InvalidStatusTransition()

        return destination

    async def upload_video(self, file: UploadSource, user_id: int) -> VideoDetails:
        await self.validator.validate_size(file)
        await self.validator.validate_content(file)

        prefix = f"videos/{uuid4().hex}"
        filename = cast(str, file.filename)
        raw_key = f"{prefix}/raw{Path(filename).suffix.lower()}"
        processed_key = f"{prefix}/processed.mp4"
        thumbnail_key = f"{prefix}/thumbnail.png"

        temp_raw_path = temp_processed_path = temp_thumbnail_path = None
        uploaded_keys: list[str] = []
        video_id = None
        status: VideoStatus | None = None

        try:
            temp_raw_path = await self.files.save_temp_file(file)
            info = await self.processor.probe(temp_raw_path)
            self.validator.validate_metadata(info)

            uploaded_keys.append(raw_key)
            await self.storage.upload(temp_raw_path, raw_key)

            video_id = await self.repo.create_video(
                filename=filename,
                raw_key=raw_key,
                owner_id=user_id,
                status=VideoStatus.UPLOADED,
            )
            status = VideoStatus.UPLOADED
            status = await self._transition(video_id, status, VideoStatus.PROCESSING)

            temp_processed_path = self.files.create_temp_path(".mp4")
            temp_thumbnail_path = self.files.create_temp_path(".png")
            await self.processor.normalize_video(temp_raw_path, temp_processed_path)
            await self.processor.generate_thumbnail(temp_processed_path, temp_thumbnail_path)
            for path, key in (
                (temp_processed_path, processed_key),
                (temp_thumbnail_path, thumbnail_key),
            ):
                uploaded_keys.append(key)
                await self.storage.upload(path, key)

            await self.repo.update_processed_video(video_id, processed_key, thumbnail_key)
            status = VideoStatus.PROCESSED
            return await self.repo.refresh_video(video_id)

        except Exception:
            try:
                await self.repo.rollback()
            except Exception:
                logger.exception("Failed to roll back upload transaction")

            if video_id is None:
                await self._remove_uploaded_objects(reversed(uploaded_keys))
            elif status == VideoStatus.PROCESSING:
                await self._remove_uploaded_objects(
                    key for key in reversed(uploaded_keys) if key != raw_key
                )
                try:
                    await self._transition(video_id, status, VideoStatus.FAILED)
                except Exception:
                    logger.exception("Failed to mark video as failed")
            raise

        finally:
            for path in (temp_raw_path, temp_processed_path, temp_thumbnail_path):
                if path:
                    try:
                        self.files.remove_temp_file(path)
                    except OSError:
                        logger.exception("Failed to remove temporary file")

    async def _remove_uploaded_objects(self, keys: Iterable[str]) -> None:
        for key in keys:
            try:
                await self.storage.delete(key)
            except Exception:
                logger.exception("Failed to remove upload %s", key)

    async def delete_video(self, video_id: int, user_id: int) -> None:
        video = await self.repo.get_video_for_deletion(video_id)
        # The legacy delete path checks ownership before checking for a missing row.
        if user_id != getattr(video, "owner_id"):
            raise DeletePermissionDeniedError()

        if not video:
            raise VideoNotFoundError()

        await self.files.delete_local_files(video)
        await self.repo.delete_video(video_id)
        await self.storage.delete(key=f"videos/{video.id}/processed.mp4")
        await self.storage.delete(key=f"videos/{video.id}/thumbnail.png")

    async def show_video(self, video_id: int) -> VideoDetails:
        video = await self.repo.get_video(video_id)
        if not video:
            raise VideoNotFoundError()
        return video

    async def show_videos(self) -> list[VideoDetails]:
        return await self.repo.get_videos()
