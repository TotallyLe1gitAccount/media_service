from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError, ResponseError

from exceptions.video import VideoQueueUnavailableError

VIDEO_STREAM = "media:video:jobs"
VIDEO_GROUP = "media:video:workers"
RECLAIM_IDLE_MS = 60_000
READ_BLOCK_MS = 2_000


def create_redis_client(url: str) -> Redis:
    return Redis.from_url(
        url,
        decode_responses=True,
        legacy_responses=False,
        socket_connect_timeout=2,
        socket_timeout=5,
        retry=Retry(NoBackoff(), 0),
    )


class RedisVideoQueue:
    def __init__(self, client: Redis):
        self.client = client
        self._claim_cursor = "0-0"

    async def enqueue(self, video_id: int) -> None:
        try:
            await self.client.xadd(VIDEO_STREAM, {"video_id": video_id})
        except RedisError as exc:
            raise VideoQueueUnavailableError() from exc

    async def ensure_group(self) -> None:
        try:
            await self.client.xgroup_create(
                VIDEO_STREAM, VIDEO_GROUP, id="0", mkstream=True
            )
        except ResponseError as exc:
            if not str(exc).startswith("BUSYGROUP "):
                raise

    async def next_message(self, consumer: str) -> tuple[str, dict[str, str]] | None:
        self._claim_cursor, claimed, _ = await self.client.xautoclaim(
            VIDEO_STREAM,
            VIDEO_GROUP,
            consumer,
            min_idle_time=RECLAIM_IDLE_MS,
            start_id=self._claim_cursor,
            count=1,
        )
        if claimed:
            return claimed[0]

        streams = await self.client.xreadgroup(
            VIDEO_GROUP, consumer, {VIDEO_STREAM: ">"}, count=1, block=READ_BLOCK_MS
        )
        messages = streams.get(VIDEO_STREAM)
        return messages[0] if messages else None

    async def acknowledge(self, message_id: str) -> None:
        async with self.client.pipeline(transaction=True) as pipe:
            pipe.xack(VIDEO_STREAM, VIDEO_GROUP, message_id)
            pipe.xdel(VIDEO_STREAM, message_id)
            await pipe.execute()
