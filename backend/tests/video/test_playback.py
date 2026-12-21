from datetime import datetime, timezone
from unittest.mock import AsyncMock, Mock

import pytest

from application.video import PLAYBACK_URL_TTL_SECONDS, VideoService
from application.video_ports import VideoDetails, VideoRepository, VideoStorage
from domain.video import VideoStatus
from exceptions.video import VideoNotFoundError, VideoNotReadyError

pytestmark = pytest.mark.asyncio


@pytest.fixture
def playback():
    repo = AsyncMock(spec=VideoRepository)
    storage = AsyncMock(spec=VideoStorage)
    return VideoService(Mock(), Mock(), Mock(), repo, storage), repo, storage


async def test_playback_does_not_sign_video_missing_from_owners_library(playback):
    service, repo, storage = playback
    repo.get_owned_video.return_value = None

    with pytest.raises(VideoNotFoundError):
        await service.playback_url(17, 42)

    repo.get_owned_video.assert_awaited_once_with(17, 42)
    storage.presign_get.assert_not_awaited()


async def test_playback_requires_processed_status_even_with_a_key(playback):
    service, repo, storage = playback
    repo.get_owned_video.return_value = VideoDetails(
        17, "sample.mp4", "videos/sample/processed.mp4",
        datetime.now(timezone.utc), VideoStatus.FAILED,
    )

    with pytest.raises(VideoNotReadyError):
        await service.playback_url(17, 42)

    storage.presign_get.assert_not_awaited()


async def test_playback_signs_processed_object_for_owner(playback):
    service, repo, storage = playback
    key = "videos/sample/processed.mp4"
    repo.get_owned_video.return_value = VideoDetails(
        17, "sample.mp4", key, datetime.now(timezone.utc), VideoStatus.PROCESSED,
    )
    storage.presign_get.return_value = "https://storage.example/temporary-url"

    assert await service.playback_url(17, 42) == storage.presign_get.return_value
    storage.presign_get.assert_awaited_once_with(key, PLAYBACK_URL_TTL_SECONDS, "video/mp4")
