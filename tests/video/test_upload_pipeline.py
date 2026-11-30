from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from application.video import VideoService
from application.video_ports import (
    VideoDetails,
    VideoProcessor,
    VideoRepository,
    VideoStorage,
)
from domain.video import VideoStatus
from infrastructure.media.temp_files import VideoSaver


@pytest.fixture
def pipeline(tmp_path):
    raw = tmp_path / "raw.mp4"
    raw.write_bytes(b"video")
    processed = tmp_path / "processed.mp4"
    thumbnail = tmp_path / "thumbnail.png"

    files = Mock(spec=VideoSaver)
    files.save_temp_file.return_value = str(raw)
    files.create_temp_path.side_effect = [str(processed), str(thumbnail)]
    files.remove_temp_file.side_effect = VideoSaver().remove_temp_file
    validator = Mock(validate_size=AsyncMock(), validate_content=AsyncMock())
    processor = AsyncMock(spec=VideoProcessor)
    processor.normalize_video.side_effect = lambda src, dst: processed.write_bytes(b"processed")
    processor.generate_thumbnail.side_effect = lambda src, dst: thumbnail.write_bytes(b"thumbnail")

    video = VideoDetails(
        id=1,
        filename="video.mp4",
        processed_key="videos/test/processed.mp4",
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        status=VideoStatus.PROCESSED,
    )
    repo = AsyncMock(spec=VideoRepository)
    repo.create_video.return_value = video.id
    repo.update_status.return_value = True
    repo.refresh_video.return_value = video
    storage = AsyncMock(spec=VideoStorage)
    service = VideoService(validator, processor, files, repo, storage)
    return SimpleNamespace(
        service=service,
        repo=repo,
        storage=storage,
        validator=validator,
        files=files,
        processor=processor,
        file=SimpleNamespace(filename="video.mp4"),
        video=video,
        paths=(raw, processed, thumbnail),
    )


@pytest.mark.asyncio
async def test_upload_processes_and_cleans_temporary_files(pipeline):
    p = pipeline
    result = await p.service.upload_video(p.file, 42)
    assert result is p.video
    assert p.storage.upload.await_count == 3
    p.repo.update_status.assert_awaited_once_with(1, VideoStatus.UPLOADED, VideoStatus.PROCESSING)
    p.repo.update_processed_video.assert_awaited_once()
    p.repo.refresh_video.assert_awaited_once_with(p.video.id)
    assert all(not path.exists() for path in p.paths)


@pytest.mark.asyncio
async def test_oversized_file_is_not_copied(pipeline):
    p = pipeline
    p.validator.validate_size.side_effect = ValueError("too large")
    with pytest.raises(ValueError, match="too large"):
        await p.service.upload_video(p.file, 42)
    p.validator.validate_content.assert_not_awaited()
    p.files.save_temp_file.assert_not_awaited()
    p.storage.upload.assert_not_awaited()


@pytest.mark.asyncio
async def test_database_failure_removes_uploaded_raw_object(pipeline):
    p = pipeline
    p.repo.create_video.side_effect = RuntimeError("database unavailable")
    with pytest.raises(RuntimeError, match="database unavailable"):
        await p.service.upload_video(p.file, 42)
    raw_key = p.storage.upload.await_args.args[1]
    p.storage.delete.assert_awaited_once_with(raw_key)
    p.repo.rollback.assert_awaited_once()
    assert not p.paths[0].exists()


@pytest.mark.asyncio
async def test_processing_failure_marks_failed_and_preserves_raw(pipeline):
    p = pipeline
    p.processor.normalize_video.side_effect = RuntimeError("ffmpeg failed")
    with pytest.raises(RuntimeError, match="ffmpeg failed"):
        await p.service.upload_video(p.file, 42)
    p.repo.update_status.assert_any_await(1, VideoStatus.PROCESSING, VideoStatus.FAILED)
    p.storage.delete.assert_not_awaited()
    assert all(not path.exists() for path in p.paths)


@pytest.mark.asyncio
async def test_thumbnail_upload_failure_removes_derived_objects(pipeline):
    p = pipeline
    p.storage.upload.side_effect = [None, None, RuntimeError("storage failed")]
    with pytest.raises(RuntimeError, match="storage failed"):
        await p.service.upload_video(p.file, 42)
    keys = [call.args[1] for call in p.storage.upload.await_args_list]
    assert [call.args[0] for call in p.storage.delete.await_args_list] == keys[:0:-1]
    p.repo.update_status.assert_any_await(1, VideoStatus.PROCESSING, VideoStatus.FAILED)
    assert all(not path.exists() for path in p.paths)
