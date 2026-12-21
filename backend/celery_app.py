from celery import Celery

from config import get_settings

settings = get_settings()
celery_app = Celery(
    "videohosting",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["infrastructure.video_worker"],
)
celery_app.conf.update(
    task_default_queue=settings.celery_queue,
    task_acks_late=settings.celery_acks_late,
    task_reject_on_worker_lost=settings.celery_reject_on_worker_lost,
    worker_prefetch_multiplier=settings.celery_prefetch,
    result_expires=settings.celery_result_expires,
    broker_connection_retry_on_startup=settings.celery_retry_on_startup,
    beat_schedule={
        "cleanup-media": {
            "task": "media.cleanup",
            "schedule": settings.celery_cleanup_interval,
        },
    },
)
