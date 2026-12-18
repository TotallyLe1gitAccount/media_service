from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from database.repositories.video import VideoCRUD
from exceptions.video import (
    LegacyVideoError,
    VideoBusyError,
    VideoQueueUnavailableError,
)
from infrastructure import video_worker
from infrastructure.video_queue import CeleryVideoQueue, celery_app

pytestmark = pytest.mark.asyncio


async def test_publish(monkeypatch):
    send = Mock()
    monkeypatch.setattr(celery_app, "send_task", send)
    await CeleryVideoQueue().enqueue(14)
    send.assert_called_once_with("media.process", args=[14], retry=False)
    send.side_effect = ConnectionError()
    with pytest.raises(VideoQueueUnavailableError):
        await CeleryVideoQueue().enqueue(15)


async def test_delete_uses_uuid_keys():
    db = AsyncMock(spec=AsyncSession)
    db.scalar.return_value = True
    db.get.return_value = SimpleNamespace(
        raw_key="videos/abc/raw.webm", processed_key=None, thumbnail_key=None
    )
    await VideoCRUD().delete_video(db, 54)
    assert {row.key for row in db.add_all.call_args.args[0]} == {
        "videos/abc/raw.webm",
        "videos/abc/processed.mp4",
        "videos/abc/thumbnail.png",
    }
    db.commit.assert_awaited_once()


@pytest.mark.parametrize(
    "locked,error", [(False, VideoBusyError), (True, LegacyVideoError)]
)
async def test_protect_busy_or_legacy(locked, error):
    db = AsyncMock(spec=AsyncSession)
    db.scalar.return_value = locked
    db.get.return_value = SimpleNamespace(raw_key="uploads/raw/f.mp4")
    with pytest.raises(error):
        await VideoCRUD().delete_video(db, 54)
    db.commit.assert_not_awaited()


async def test_cleanup_retries_failed_keys(monkeypatch):
    db = AsyncMock(spec=AsyncSession)
    rows = [SimpleNamespace(key=k, attempts=0) for k in ["a", "b"]]
    db.scalars.return_value = Mock()
    db.scalars.return_value.all.return_value = rows
    factory = Mock()
    factory.begin.return_value = AsyncMock()
    factory.begin.return_value.__aenter__.return_value = db
    monkeypatch.setattr(video_worker, "session_factory", factory)
    storage = AsyncMock()
    storage.delete.side_effect = [ConnectionError(), None]
    assert await video_worker.cleanup(storage) == 1
    assert rows[0].attempts == 1
    db.delete.assert_awaited_once_with(rows[1])
