from celery_app import celery_app
from exceptions.video import VideoQueueUnavailableError
from infrastructure.threading import run_blocking


class CeleryVideoQueue:
    async def enqueue(self, video_id: int) -> None:
        try:
            await run_blocking(
                lambda: celery_app.send_task(
                    "media.process", args=[video_id], retry=False
                )
            )
        except Exception as exc:
            raise VideoQueueUnavailableError() from exc
