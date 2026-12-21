from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from application.video import VideoService
from application.video_ports import (
    VideoDetails,
    VideoJobQueue,
    VideoProcessor,
    VideoRepository,
    VideoStorage,
)
from domain.video import VideoStatus
from exceptions.video import VideoQueueUnavailableError
from infrastructure.media.temp_files import VideoSaver

pytestmark = pytest.mark.asyncio


@pytest.fixture
def pipeline(tmp_path):
    raw = tmp_path / "raw.mp4"
    raw.write_bytes(b"video")
    files = Mock(spec=VideoSaver)
    files.save_temp_file.return_value = str(raw)
    files.remove_temp_file.side_effect = VideoSaver().remove_temp_file
    validator = Mock(validate_size=AsyncMock(), validate_content=AsyncMock())
    processor = AsyncMock(spec=VideoProcessor)
    video = VideoDetails(
        id=1,
        filename="video.mp4",
        processed_key=None,
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        status=VideoStatus.UPLOADED,
    )
    repo = AsyncMock(spec=VideoRepository)
    repo.create_video.return_value = video.id
    repo.refresh_video.return_value = video
    storage = AsyncMock(spec=VideoStorage)
    return SimpleNamespace(
        service=VideoService(validator, processor, files, repo, storage),
        repo=repo,
        storage=storage,
        validator=validator,
        files=files,
        processor=processor,
        file=SimpleNamespace(filename="video.mp4"),
        video=video,
        raw=raw,
        queue=AsyncMock(spec=VideoJobQueue),
    )


async def test_upload_enqueues_committed_video_without_processing(pipeline):
    p = pipeline

    async def verify_publication(video_id):
        p.storage.upload.assert_awaited_once()
        p.repo.create_video.assert_awaited_once()
        assert video_id == p.video.id
        assert p.repo.create_video.await_args.kwargs["status"] == VideoStatus.UPLOADED

    p.queue.enqueue.side_effect = verify_publication
    result = await p.service.upload_video(p.file, 42, p.queue)
    assert result is p.video
    p.queue.enqueue.assert_awaited_once_with(p.video.id)
    p.processor.normalize_video.assert_not_awaited()
    p.processor.generate_thumbnail.assert_not_awaited()
    assert not p.raw.exists()


async def test_oversized_file_is_not_copied(pipeline):
    p = pipeline
    p.validator.validate_size.side_effect = ValueError("too large")
    with pytest.raises(ValueError, match="too large"):
        await p.service.upload_video(p.file, 42, p.queue)
    p.validator.validate_content.assert_not_awaited()
    p.files.save_temp_file.assert_not_awaited()
    p.storage.upload.assert_not_awaited()
    p.queue.enqueue.assert_not_awaited()


async def test_database_failure_removes_uploaded_raw_object(pipeline):
    p = pipeline
    p.repo.create_video.side_effect = RuntimeError("database unavailable")
    with pytest.raises(RuntimeError, match="database unavailable"):
        await p.service.upload_video(p.file, 42, p.queue)
    raw_key = p.storage.upload.await_args.args[1]
    p.storage.delete.assert_awaited_once_with(raw_key)
    p.repo.rollback.assert_awaited_once()
    p.queue.enqueue.assert_not_awaited()
    assert not p.raw.exists()


async def test_queue_failure_marks_unclaimed_video_failed_and_preserves_raw(pipeline):
    p = pipeline
    p.queue.enqueue.side_effect = VideoQueueUnavailableError
    with pytest.raises(VideoQueueUnavailableError):
        await p.service.upload_video(p.file, 42, p.queue)
    p.repo.update_status.assert_awaited_once_with(
        p.video.id, VideoStatus.UPLOADED, VideoStatus.FAILED
    )
    p.storage.delete.assert_not_awaited()
    assert not p.raw.exists()


async def test_delete_requires_owner(pipeline):
    from exceptions.video import DeletePermissionDeniedError, VideoNotFoundError

    pipeline.repo.get_video_for_deletion.return_value = None
    with pytest.raises(VideoNotFoundError):
        await pipeline.service.delete_video(17, 1)
    pipeline.repo.get_video_for_deletion.return_value = SimpleNamespace(owner_id=2)
    with pytest.raises(DeletePermissionDeniedError):
        await pipeline.service.delete_video(17, 1)
    pipeline.repo.delete_video.assert_not_awaited()
    await pipeline.service.delete_video(17, 2)
    pipeline.repo.delete_video.assert_awaited_once_with(17)


@pytest.mark.parametrize("stage", ["probe", "check_first_frame"])
async def test_invalid_media_never_reaches_storage(pipeline, stage):
    from exceptions.validation import InvalidContentError

    p = pipeline
    getattr(p.processor, stage).side_effect = InvalidContentError()
    with pytest.raises(InvalidContentError):
        await p.service.upload_video(p.file, 42, p.queue)
    p.repo.create_video.assert_not_awaited()
    p.storage.upload.assert_not_awaited()
    p.queue.enqueue.assert_not_awaited()
    assert not p.raw.exists()
