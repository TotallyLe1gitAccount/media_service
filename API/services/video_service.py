import os
import logging
from API.services.processing.thumbnail import generate_thumbnail
from database.models import VideoStatus
from exceptions.video import VideoNotFoundError, DeletePermissionDeniedError
from storage.storage import YandexStorage
from API.services.processing.video_state import ALLOWED_TRANSITIONS
from exceptions.video import InvalidStatusTransition
from contextlib import suppress
from pathlib import Path
from uuid import uuid4
from fastapi.concurrency import run_in_threadpool

class VideoService:
    def __init__(self, validator, normalizer, saver, repo, storage : YandexStorage):
        self.validator = validator
        self.normalizer = normalizer
        self.saver = saver
        self.repo = repo
        self.storage = storage

    def _transition(self, db, video_id : int, src: VideoStatus, dst: VideoStatus) -> VideoStatus:
        if dst not in ALLOWED_TRANSITIONS[src]:
            raise InvalidStatusTransition()

        if not self.repo.update_status(db, video_id, src, dst):
            raise InvalidStatusTransition()

        return dst

    def _safe_remove(self, path: str | None) -> None:
        if path:
            with suppress(FileNotFoundError):
                Path(path).unlink()

    async def upload_video(self, file, db, user_id):
        await run_in_threadpool(self.validator.validate_size, file)
        await self.validator.validate_content(file)
        prefix = f"videos/{uuid4().hex}"
        raw_key = f"{prefix}/raw{Path(file.filename).suffix.lower()}"
        processed_key = f"{prefix}/processed.mp4"
        thumbnail_key = f"{prefix}/thumbnail.png"

        temp_raw_path = temp_processed_path = temp_thumbnail_path = None
        uploaded_keys: list[str] = []
        video = None
        status: VideoStatus | None = None

        try:
            temp_raw_path = await self.saver.save_temp_file(file)

            info = await run_in_threadpool(
                self.normalizer.probe,
                temp_raw_path)

            self.validator.validate_metadata(info)

            uploaded_keys.append(raw_key)
            await run_in_threadpool(self.storage.upload, temp_raw_path, raw_key)


            video = await run_in_threadpool(self.repo.create_video,
                db=db,
                filename=file.filename,
                raw_key=raw_key,
                processed_key=None,
                thumbnail_key=None,
                owner_id=user_id,
                status=VideoStatus.UPLOADED,
            )

            status = VideoStatus.UPLOADED

            status = await run_in_threadpool(self._transition,
                db,
                video.id,
                status,
                VideoStatus.PROCESSING
            )

            temp_processed_path = self.saver.create_temp_path(".mp4")
            temp_thumbnail_path = self.saver.create_temp_path(".png")
            await run_in_threadpool(
                self.normalizer.normalize_video, temp_raw_path, temp_processed_path
            )
            await run_in_threadpool(
                generate_thumbnail, temp_processed_path, temp_thumbnail_path
            )
            for path, key in (
                (temp_processed_path, processed_key),
                (temp_thumbnail_path, thumbnail_key),
            ):
                uploaded_keys.append(key)
                await run_in_threadpool(self.storage.upload, path, key)

            await run_in_threadpool(
                self.repo.update_processed_video,
                db, video.id, processed_key, thumbnail_key,
            )
            status = VideoStatus.PROCESSED
            await run_in_threadpool(db.refresh, video)
            return video

        except Exception:
            try:
                await run_in_threadpool(db.rollback)
            except Exception:
                logging.getLogger(__name__).exception("Failed to roll back upload transaction")
            if video is None:
                for key in reversed(uploaded_keys):
                    try:
                        await run_in_threadpool(self.storage.delete, key)
                    except Exception:
                        logging.getLogger(__name__).exception("Failed to remove upload %s", key)
            elif status == VideoStatus.PROCESSING:
                for key in reversed(uploaded_keys):
                    if key == raw_key:
                        continue
                    try:
                        await run_in_threadpool(self.storage.delete, key)
                    except Exception:
                        logging.getLogger(__name__).exception("Failed to remove upload %s", key)
                try:
                    await run_in_threadpool(
                        self._transition, db, video.id, status, VideoStatus.FAILED
                    )
                except Exception:
                    logging.getLogger(__name__).exception("Failed to mark video as failed")
            raise

        finally:
            for path in (temp_raw_path, temp_processed_path, temp_thumbnail_path):
                try:
                    self._safe_remove(path)
                except OSError:
                    logging.getLogger(__name__).exception("Failed to remove temporary file")



    def delete_video(self, db, video_id, user_id):
        video = self.repo.get_video(db, video_id)

        if user_id != video.owner_id:
            raise DeletePermissionDeniedError()

        if not video:
            raise VideoNotFoundError()

        if os.path.exists(video.raw_path):
            os.remove(video.raw_path)

        if os.path.exists(video.processed_path):
            os.remove(video.processed_path)

        self.repo.delete_video(db, video_id)
        self.storage.delete(key=f"videos/{video.id}/processed.mp4")
        self.storage.delete(key=f"videos/{video.id}/thumbnail.png")

    def show_video(self, db, video_id):
        video = self.repo.get_video(db, video_id)

        if not video:
            raise VideoNotFoundError()

        return {
        "data": video
        }


    def show_videos(self, db):
        videos = self.repo.get_videos(db)
        return {"data": videos}


    def check_processed_videos_paths(self, db):
        videos = self.repo.get_processed_videos()

        for video in videos:
            if not os.path.isfile(video.raw_path):
                self.repo.update_status(db, video.id, VideoStatus.FAILED)
                continue

            if not os.path.isfile(video.processed_path):
                self.repo.update_status(db, video.id, VideoStatus.FAILED)
                continue

            continue

