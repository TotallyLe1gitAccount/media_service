from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from API.core.dependencies import get_video_service
from application.video import VideoService
from application.video_ports import VideoDetails, VideoRepository
from auth.dependencies import get_current_user
from domain.video import VideoStatus
from domain.video_validation import validate_metadata
from exceptions.validation import (
    InvalidContentError,
    VideoTooLongError,
    VideoTooShortError,
)
from infrastructure.media.video_normalization import VideoNormalizer
from main import app


@pytest.fixture
def library(monkeypatch):
    repo = AsyncMock(spec=VideoRepository)
    service = VideoService(Mock(), Mock(), Mock(), repo, Mock())
    monkeypatch.setitem(app.dependency_overrides, get_video_service, lambda: service)
    with TestClient(app) as client:
        yield client, repo


def test_metadata_requires_session(library):
    client, repo = library
    for path in ("/videos/", "/videos/mine", "/videos/12"):
        assert client.get(path).status_code == 401
    assert not repo.mock_calls


def test_metadata_only_uses_owner_queries(library, monkeypatch):
    client, repo = library
    monkeypatch.setitem(
        app.dependency_overrides, get_current_user, lambda: SimpleNamespace(id=42)
    )
    video = VideoDetails(
        12, "clip.mp4", None, datetime.now(timezone.utc), VideoStatus.UPLOADED
    )
    repo.get_owned_videos.return_value = [video]
    response = client.get("/videos/")
    assert response.status_code == 200
    assert [v["id"] for v in response.json()["data"]] == [12]
    assert response.headers["cache-control"] == "private, no-store"
    repo.get_owned_videos.assert_awaited_once_with(42)
    repo.get_owned_video.return_value = None
    assert client.get("/videos/13").status_code == 404
    repo.get_owned_video.assert_awaited_once_with(13, 42)
    repo.get_owned_video.return_value = video
    response = client.get("/videos/12")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    repo.get_videos.assert_not_awaited()
    repo.get_video.assert_not_awaited()


@pytest.mark.parametrize(
    ("duration", "error", "code"),
    [(601, VideoTooLongError, "video_too_long"), (0, VideoTooShortError, "video_too_short")],
)
def test_duration_error_codes(duration, error, code):
    stream = dict(
        codec_type="video", codec_name="h264", width=320, height=240, avg_frame_rate="25/1"
    )
    with pytest.raises(error) as raised:
        validate_metadata({"streams": [stream], "format": {"duration": duration}})
    assert raised.value.code == code


def test_truncated_container_is_a_client_error(tmp_path):
    path = tmp_path / "truncated.mp4"
    path.write_bytes(bytes.fromhex("000000186674797069736f6d0000020069736f6d69736f32"))
    with pytest.raises(InvalidContentError):
        VideoNormalizer().probe(str(path))


def test_unavailable_probe_is_not_invalid_content(tmp_path, monkeypatch):
    path = tmp_path / "sample.mp4"
    path.touch()
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(FileNotFoundError):
        VideoNormalizer().probe(str(path))
