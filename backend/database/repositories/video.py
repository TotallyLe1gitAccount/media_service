from collections.abc import Sequence
from pathlib import PurePosixPath

from sqlalchemy import delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import ObjectCleanup, Video
from domain.video import VideoStatus, can_transition
from exceptions.video import LegacyVideoError, VideoBusyError, VideoNotFoundError

VIDEO_LOCK_NAMESPACE = 0x4D454449


class VideoCRUD:
    async def create_video(
        self,
        db: AsyncSession,
        filename: str,
        raw_key: str,
        processed_key: str | None,
        owner_id: int,
        status: VideoStatus,
        thumbnail_key: str | None,
    ) -> Video:
        video = Video(
            filename=filename,
            raw_key=raw_key,
            processed_key=processed_key,
            owner_id=owner_id,
            status=status,
            thumbnail_key=thumbnail_key,
        )
        db.add(video)
        await db.commit()
        return video

    async def get_video(self, db: AsyncSession, id: int) -> Video | None:
        return await db.scalar(select(Video).where(Video.id == id))

    async def get_videos(self, db: AsyncSession, limit: int = 1000) -> Sequence[Video]:
        return (await db.scalars(select(Video).limit(limit))).all()

    async def get_owned_video(
        self, db: AsyncSession, id: int, owner_id: int
    ) -> Video | None:
        return await db.scalar(select(Video).where(Video.id == id, Video.owner_id == owner_id))

    async def get_owned_videos(
        self, db: AsyncSession, owner_id: int, limit: int = 1000
    ) -> Sequence[Video]:
        statement = (
            select(Video)
            .where(Video.owner_id == owner_id)
            .order_by(Video.created_at.desc(), Video.id.desc())
            .limit(limit)
        )
        return (await db.scalars(statement)).all()

    async def delete_video(self, db: AsyncSession, id: int) -> None:
        if not await db.scalar(
            text("SELECT pg_try_advisory_xact_lock(:ns, :id)"),
            {"ns": VIDEO_LOCK_NAMESPACE, "id": id},
        ):
            raise VideoBusyError()
        video = await db.get(Video, id, populate_existing=True, with_for_update=True)
        if video is None:
            raise VideoNotFoundError()
        if not video.raw_key.startswith("videos/"):
            raise LegacyVideoError()
        prefix = PurePosixPath(video.raw_key).parent
        keys = {
            video.raw_key,
            video.processed_key,
            video.thumbnail_key,
            str(prefix / "processed.mp4"),
            str(prefix / "thumbnail.png"),
        }
        db.add_all(ObjectCleanup(key=key) for key in keys if key)
        await db.execute(delete(Video).where(Video.id == id))
        await db.commit()

    async def update_status(
        self,
        db: AsyncSession,
        id: int,
        old_status: VideoStatus,
        new_status: VideoStatus,
    ) -> bool:
        if not can_transition(old_status, new_status):
            return False

        statement = (
            update(Video)
            .where(Video.id == id, Video.status == old_status)
            .values(status=new_status)
            .returning(Video.id)
        )
        updated_id = await db.scalar(statement)
        await db.commit()
        return updated_id is not None

    async def get_processed_videos(
        self, db: AsyncSession, limit: int = 1000
    ) -> Sequence[Video]:
        statement = (
            select(Video).where(Video.status == VideoStatus.PROCESSED).limit(limit)
        )
        return (await db.scalars(statement)).all()

    async def update_processed_video(
        self,
        db: AsyncSession,
        video_id: int,
        processed_key: str,
        thumbnail_key: str,
    ) -> bool:
        statement = (
            update(Video)
            .where(Video.id == video_id, Video.status == VideoStatus.PROCESSING)
            .values(
                processed_key=processed_key,
                thumbnail_key=thumbnail_key,
                status=VideoStatus.PROCESSED,
            )
            .returning(Video.id)
        )
        updated_id = await db.scalar(statement)
        await db.commit()
        return updated_id is not None

    async def get_video_by_raw_key(
        self, db: AsyncSession, raw_key: str
    ) -> Video | None:
        return await db.scalar(select(Video).where(Video.raw_key == raw_key))

    async def get_video_by_processed_path(
        self, db: AsyncSession, processed_key: str
    ) -> Video | None:
        return await db.scalar(
            select(Video).where(Video.processed_key == processed_key)
        )
