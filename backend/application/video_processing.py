import logging
from pathlib import PurePosixPath

from application.video_ports import (
    VideoFiles,
    VideoProcessor,
    VideoRepository,
    VideoStorage,
)
from domain.video import VideoStatus
from exceptions.video import InvalidStatusTransition

logger = logging.getLogger(__name__)


class VideoProcessingService:
    def __init__(
        self,
        processor: VideoProcessor,
        files: VideoFiles,
        repo: VideoRepository,
        storage: VideoStorage,
    ):
        self.processor = processor
        self.files = files
        self.repo = repo
        self.storage = storage

    async def process(self, video_id: int) -> None:
        """Process a durable upload while the caller owns its processing lock."""
        video = await self.repo.get_video_for_processing(video_id)
        if video is None or video.status in {VideoStatus.PROCESSED, VideoStatus.FAILED}:
            return

        if video.status == VideoStatus.UPLOADED and not await self.repo.update_status(
            video_id, VideoStatus.UPLOADED, VideoStatus.PROCESSING
        ):
            return

        prefix = PurePosixPath(video.raw_key).parent
        processed_key = str(prefix / "processed.mp4")
        thumbnail_key = str(prefix / "thumbnail.png")
        temp_paths: list[str] = []
        uploaded_keys: list[str] = []

        try:
            raw_path = self.files.create_temp_path(".mp4")
            temp_paths.append(raw_path)
            processed_path = self.files.create_temp_path(".mp4")
            temp_paths.append(processed_path)
            thumbnail_path = self.files.create_temp_path(".png")
            temp_paths.append(thumbnail_path)

            await self.storage.download(video.raw_key, raw_path)
            await self.processor.normalize_video(raw_path, processed_path)
            await self.processor.generate_thumbnail(processed_path, thumbnail_path)
            for path, key in (
                (processed_path, processed_key),
                (thumbnail_path, thumbnail_key),
            ):
                uploaded_keys.append(key)
                await self.storage.upload(path, key)

            if not await self.repo.update_processed_video(
                video_id, processed_key, thumbnail_key
            ):
                raise InvalidStatusTransition()

        except Exception:
            logger.exception("Video processing failed for video %s", video_id)
            await self.repo.rollback()
            if not await self.repo.update_status(
                video_id, VideoStatus.PROCESSING, VideoStatus.FAILED
            ):
                current = await self.repo.get_video_for_processing(video_id)
                if current is not None:
                    # A lost DB reply can hide a successful final commit.
                    if current.status == VideoStatus.PROCESSED:
                        return
                    if current.status != VideoStatus.FAILED:
                        raise

            for key in reversed(uploaded_keys):
                try:
                    await self.storage.delete(key)
                except Exception:
                    logger.exception("Failed to remove derived object %s", key)

        finally:
            for path in temp_paths:
                try:
                    self.files.remove_temp_file(path)
                except OSError:
                    logger.exception("Failed to remove temporary file %s", path)
