import asyncio
import logging
import signal
import sys
from socket import gethostname
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql.elements import TextClause

from application.video_processing import VideoProcessingService
from config import get_settings
from database.adapters import SqlAlchemyVideoRepository
from database.core import engine, session_factory
from database.repositories.video import VideoCRUD
from infrastructure.media.processor import FFmpegProcessor
from infrastructure.media.temp_files import VideoSaver
from infrastructure.video_queue import RedisVideoQueue, create_redis_client
from infrastructure.video_storage import ThreadedVideoStorage
from storage.storage import YandexStorage

logger = logging.getLogger(__name__)
VIDEO_LOCK_NAMESPACE = 0x4D454449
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


async def handle_delivery(
    queue: RedisVideoQueue,
    storage: ThreadedVideoStorage,
    message_id: str,
    fields: dict[str, str],
) -> None:
    try:
        video_id = int(fields["video_id"])
        if not 0 < video_id <= 2**31 - 1:
            raise ValueError("video_id is outside the database integer range")
    except (KeyError, ValueError):
        logger.error("Discarding invalid video task %s", message_id)
        await queue.acknowledge(message_id)
        return

    try:
        completed = await process_job(video_id, storage)
    except Exception:
        logger.exception(
            "Video task %s remains pending for video %s", message_id, video_id
        )
        return

    if completed:
        await queue.acknowledge(message_id)


async def run_worker() -> None:
    stopped = asyncio.Event()
    if sys.platform != "win32":
        loop = asyncio.get_running_loop()
        for signum in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(signum, stopped.set)

    consumer = f"{gethostname()}-{uuid4().hex}"
    settings = get_settings()
    storage = ThreadedVideoStorage(YandexStorage())
    try:
        async with create_redis_client(settings.redis_url.get_secret_value()) as client:
            queue = RedisVideoQueue(client)
            await queue.ensure_group()
            logger.info("Started video worker %s", consumer)
            while not stopped.is_set():
                message = await queue.next_message(consumer)
                if message is not None:
                    await handle_delivery(queue, storage, *message)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        pass
