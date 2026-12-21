from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from application.video_ports import (
    VideoForProcessing,
    VideoProcessor,
    VideoRepository,
    VideoStorage,
)
from application.video_processing import VideoProcessingService
from domain.video import VideoStatus
from infrastructure.media.temp_files import VideoSaver

pytestmark = pytest.mark.asyncio


@pytest.fixture
def pipeline(tmp_path):
    raw = tmp_path / "raw.mp4"
    processed = tmp_path / "processed.mp4"
    thumbnail = tmp_path / "thumbnail.png"

    files = Mock(spec=VideoSaver)
    files.create_temp_path.side_effect = [str(raw), str(processed), str(thumbnail)]
    files.remove_temp_file.side_effect = VideoSaver().remove_temp_file
    processor = AsyncMock(spec=VideoProcessor)
    processor.normalize_video.side_effect = lambda src, dst: processed.write_bytes(
        b"processed"
    )
    processor.generate_thumbnail.side_effect = lambda src, dst: thumbnail.write_bytes(
        b"thumbnail"
    )

    repo = AsyncMock(spec=VideoRepository)
    repo.get_video_for_processing.return_value = VideoForProcessing(
        raw_key="videos/test/raw.mov", status=VideoStatus.UPLOADED
    )
    repo.update_status.return_value = True
    repo.update_processed_video.return_value = True
    storage = AsyncMock(spec=VideoStorage)
    storage.download.side_effect = lambda key, dst: raw.write_bytes(b"video")
    return SimpleNamespace(
        service=VideoProcessingService(processor, files, repo, storage),
        repo=repo,
        processor=processor,
        storage=storage,
        paths=(raw, processed, thumbnail),
    )


async def test_job_downloads_raw_processes_and_cleans_temporary_files(pipeline):
    p = pipeline
    await p.service.process(1)
    p.storage.download.assert_awaited_once_with("videos/test/raw.mov", str(p.paths[0]))
    assert p.storage.upload.await_count == 2
    p.repo.update_status.assert_awaited_once_with(
        1, VideoStatus.UPLOADED, VideoStatus.PROCESSING
    )
    p.repo.update_processed_video.assert_awaited_once_with(
        1, "videos/test/processed.mp4", "videos/test/thumbnail.png"
    )
    assert all(not path.exists() for path in p.paths)


async def test_processing_failure_marks_failed_and_preserves_raw(pipeline):
    p = pipeline
    p.processor.normalize_video.side_effect = RuntimeError("ffmpeg failed")
    await p.service.process(1)
    p.repo.update_status.assert_any_await(1, VideoStatus.PROCESSING, VideoStatus.FAILED)
    p.repo.update_processed_video.assert_not_awaited()
    p.storage.delete.assert_not_awaited()
    assert all(not path.exists() for path in p.paths)


async def test_thumbnail_upload_failure_removes_derived_objects(pipeline):
    p = pipeline
    p.storage.upload.side_effect = [None, RuntimeError("storage failed")]
    await p.service.process(1)
    keys = [call.args[1] for call in p.storage.upload.await_args_list]
    assert [call.args[0] for call in p.storage.delete.await_args_list] == keys[::-1]
    p.repo.update_status.assert_any_await(1, VideoStatus.PROCESSING, VideoStatus.FAILED)
    assert all(not path.exists() for path in p.paths)


async def test_abandoned_processing_can_be_resumed(pipeline):
    p = pipeline
    p.repo.get_video_for_processing.return_value = VideoForProcessing(
        raw_key="videos/test/raw.mov", status=VideoStatus.PROCESSING
    )
    await p.service.process(1)
    p.repo.update_status.assert_not_awaited()
    p.repo.update_processed_video.assert_awaited_once()


@pytest.mark.parametrize("status", [VideoStatus.PROCESSED, VideoStatus.FAILED])
async def test_terminal_jobs_are_safe_to_redeliver(pipeline, status):
    p = pipeline
    p.repo.get_video_for_processing.return_value = VideoForProcessing(
        raw_key="videos/test/raw.mov", status=status
    )
    await p.service.process(1)
    p.storage.download.assert_not_awaited()
    p.repo.update_status.assert_not_awaited()
