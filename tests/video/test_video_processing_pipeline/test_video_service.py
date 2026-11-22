from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from API.services.file_storage import VideoSaver
from API.services.video_service import VideoService
from database.models import VideoStatus


@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    raw = tmp_path / "raw.mp4"
    raw.write_bytes(b"video")
    processed = tmp_path / "processed.mp4"
    thumbnail = tmp_path / "thumbnail.png"
    saver = Mock(spec=VideoSaver)
    saver.save_temp_file = AsyncMock(return_value=str(raw))
    saver.create_temp_path.side_effect = [str(processed), str(thumbnail)]
    validator = Mock()
    validator.validate_content = AsyncMock()
    normalizer = Mock()
    normalizer.normalize_video.side_effect = lambda src, dst: processed.write_bytes(b"processed")
    monkeypatch.setattr(
        "API.services.video_service.generate_thumbnail",
        lambda src, dst: thumbnail.write_bytes(b"thumbnail"),
    )
    video = SimpleNamespace(id=1, status=VideoStatus.UPLOADED)
    repo = Mock()
    repo.create_video.return_value = video
    repo.update_status.return_value = True
    db = Mock()
    storage = Mock()
    service = VideoService(validator, normalizer, saver, repo, storage)
    return SimpleNamespace(
        service=service, db=db, repo=repo, storage=storage,
        validator=validator, saver=saver, normalizer=normalizer,
        file=SimpleNamespace(filename="video.mp4"), video=video,
        paths=(raw, processed, thumbnail),
    )


@pytest.mark.asyncio
async def test_upload_processes_and_cleans_temporary_files(pipeline):
    p = pipeline
    result = await p.service.upload_video(p.file, p.db, 42)
    assert result is p.video
    assert p.storage.upload.call_count == 3
    p.repo.update_status.assert_called_once_with(
        p.db, 1, VideoStatus.UPLOADED, VideoStatus.PROCESSING
    )
    p.repo.update_processed_video.assert_called_once()
    p.db.refresh.assert_called_once_with(p.video)
    assert all(not path.exists() for path in p.paths)


@pytest.mark.asyncio
async def test_oversized_file_is_not_copied(pipeline):
    p = pipeline
    p.validator.validate_size.side_effect = ValueError("too large")
    with pytest.raises(ValueError, match="too large"):
        await p.service.upload_video(p.file, p.db, 42)
    p.saver.save_temp_file.assert_not_awaited()
    p.storage.upload.assert_not_called()


@pytest.mark.asyncio
async def test_database_failure_removes_uploaded_raw_object(pipeline):
    p = pipeline
    p.repo.create_video.side_effect = RuntimeError("database unavailable")
    with pytest.raises(RuntimeError, match="database unavailable"):
        await p.service.upload_video(p.file, p.db, 42)
    raw_key = p.storage.upload.call_args.args[1]
    p.storage.delete.assert_called_once_with(raw_key)
    p.db.rollback.assert_called_once()
    assert not p.paths[0].exists()


@pytest.mark.asyncio
async def test_processing_failure_marks_failed_and_preserves_raw(pipeline):
    p = pipeline
    p.normalizer.normalize_video.side_effect = RuntimeError("ffmpeg failed")
    with pytest.raises(RuntimeError, match="ffmpeg failed"):
        await p.service.upload_video(p.file, p.db, 42)
    p.repo.update_status.assert_any_call(
        p.db, 1, VideoStatus.PROCESSING, VideoStatus.FAILED
    )
    p.storage.delete.assert_not_called()
    assert all(not path.exists() for path in p.paths)


@pytest.mark.asyncio
async def test_thumbnail_upload_failure_removes_derived_objects(pipeline):
    p = pipeline
    p.storage.upload.side_effect = [None, None, RuntimeError("storage failed")]
    with pytest.raises(RuntimeError, match="storage failed"):
        await p.service.upload_video(p.file, p.db, 42)
    keys = [call.args[1] for call in p.storage.upload.call_args_list]
    assert [call.args[0] for call in p.storage.delete.call_args_list] == keys[:0:-1]
    p.repo.update_status.assert_any_call(
        p.db, 1, VideoStatus.PROCESSING, VideoStatus.FAILED
    )
    assert all(not path.exists() for path in p.paths)
