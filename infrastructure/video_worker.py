import asyncio
import logging
import signal
import sys
from socket import gethostname
from uuid import uuid4

from sqlalchemy import Connection, text
from sqlalchemy.sql.elements import TextClause

from application.video_processing import VideoProcessingService
from config import settings
from database.adapters import SqlAlchemyVideoRepository
from database.core import Sessionlocal, engine
from database.repositories.video import VideoCRUD
from infrastructure.media.processor import FFmpegProcessor
from infrastructure.media.temp_files import VideoSaver
from infrastructure.threading import run_blocking
from infrastructure.video_queue import RedisVideoQueue, create_redis_client
from infrastructure.video_storage import ThreadedVideoStorage
from storage.storage import YandexStorage

logger = logging.getLogger(__name__)
VIDEO_LOCK_NAMESPACE = 0x4D454449
TRY_LOCK = text("SELECT pg_try_advisory_lock(:namespace, :video_id)")
UNLOCK = text("SELECT pg_advisory_unlock(:namespace, :video_id)")


def _execute_lock_query(
    connection: Connection, query: TextClause, video_id: int
) -> bool:
    try:
        result = connection.scalar(
            query, {"namespace": VIDEO_LOCK_NAMESPACE, "video_id": video_id}
        )
        connection.commit()
    except Exception:
        # A pooled connection must never be returned with an uncertain lock.
        connection.invalidate()
        raise
    return bool(result)


async def process_job(video_id: int, storage: ThreadedVideoStorage) -> bool:
    """Process a delivery once at a time for this video across worker processes."""
    connection = await run_blocking(engine.connect)
    try:
        if not await run_blocking(_execute_lock_query, connection, TRY_LOCK, video_id):
            return False

        # A session-level lock survives the processing status commits.
        session = Sessionlocal(bind=connection)
        try:
            service = VideoProcessingService(
                processor=FFmpegProcessor(),
                files=VideoSaver(),
                repo=SqlAlchemyVideoRepository(session, VideoCRUD()),
                storage=storage,
            )
            await service.process(video_id)
        finally:
            try:
                await run_blocking(session.close)
            finally:
                if not connection.invalidated:
                    await run_blocking(
                        _execute_lock_query, connection, UNLOCK, video_id
                    )
        return True
    finally:
        await run_blocking(connection.close)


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
    storage = ThreadedVideoStorage(YandexStorage())
    async with create_redis_client(settings.redis_url) as client:
        queue = RedisVideoQueue(client)
        await queue.ensure_group()
        logger.info("Started video worker %s", consumer)
        while not stopped.is_set():
            message = await queue.next_message(consumer)
            if message is not None:
                await handle_delivery(queue, storage, *message)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        pass
