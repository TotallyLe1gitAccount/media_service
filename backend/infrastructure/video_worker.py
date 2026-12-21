import asyncio
import logging

from sqlalchemy import select, text
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql.elements import TextClause

from application.video_processing import VideoProcessingService
from celery_app import celery_app
from config import get_settings
from database.adapters import SqlAlchemyVideoRepository
from database.core import engine, session_factory
from database.models import ObjectCleanup
from database.repositories.video import VIDEO_LOCK_NAMESPACE, VideoCRUD
from infrastructure.media.processor import FFmpegProcessor
from infrastructure.media.temp_files import VideoSaver
from infrastructure.video_storage import ThreadedVideoStorage
from storage.storage import YandexStorage

logger = logging.getLogger(__name__)

TRY_LOCK = text("SELECT pg_try_advisory_lock(:namespace, :video_id)")
UNLOCK = text("SELECT pg_advisory_unlock(:namespace, :video_id)")


async def _execute_lock_query(
    connection: AsyncConnection, query: TextClause, video_id: int
) -> bool:
    try:
        result = await connection.scalar(
            query, {"namespace": VIDEO_LOCK_NAMESPACE, "video_id": video_id}
        )
        await connection.commit()
    except (Exception, asyncio.CancelledError):
        # A pooled connection must never be returned with an uncertain lock.
        await connection.invalidate()
        raise
    return bool(result)


async def process_job(video_id: int, storage: ThreadedVideoStorage) -> bool:
    """Process a delivery once at a time for this video across worker processes."""
    async with engine.connect() as connection:
        if not await _execute_lock_query(connection, TRY_LOCK, video_id):
            return False

        # A session-level lock survives the processing status commits.
        try:
            async with session_factory(bind=connection) as session:
                service = VideoProcessingService(
                    processor=FFmpegProcessor(),
                    files=VideoSaver(),
                    repo=SqlAlchemyVideoRepository(session, VideoCRUD()),
                    storage=storage,
                )
                await service.process(video_id)
        finally:
            if not connection.invalidated and not await _execute_lock_query(
                connection, UNLOCK, video_id
            ):
                await connection.invalidate()
                raise InvalidRequestError(
                    f"Unable to release the lock for video {video_id}"
                )
        return True


async def cleanup(storage: ThreadedVideoStorage) -> int:
    async with session_factory.begin() as db:
        rows = (
            await db.scalars(
                select(ObjectCleanup)
                .order_by(ObjectCleanup.attempts)
                .limit(20)
                .with_for_update(skip_locked=True)
            )
        ).all()
        removed = 0
        for row in rows:
            try:
                await storage.delete(row.key)
            except Exception:
                row.attempts += 1
                logger.exception("Will retry deletion of %s", row.key)
            else:
                await db.delete(row)
                removed += 1
        return removed


async def run_task(operation, *args):
    try:
        return await operation(*args, ThreadedVideoStorage(YandexStorage()))
    finally:
        # Each prefork task has its own event loop.
        await engine.dispose()


@celery_app.task(
    name="media.process",
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=get_settings().celery_retry_backoff,
    max_retries=get_settings().celery_max_retries,
)
def process_video(self, video_id: int):
    if not asyncio.run(run_task(process_job, video_id)):
        raise self.retry(countdown=get_settings().celery_retry_delay)


@celery_app.task(name="media.cleanup", ignore_result=True)
def cleanup_objects():
    return asyncio.run(run_task(cleanup))
