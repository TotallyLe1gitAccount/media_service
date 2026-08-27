import pytest
from unittest.mock import Mock, AsyncMock
from API.services.video_service import VideoService
from exceptions.validation import VideoFileTooBigError, InvalidContentError
import asyncio

@pytest.mark.asyncio
async def test_video_service_upload_returns_validation_size_error():
    validator = Mock()
    validator.validate_size.side_effect = VideoFileTooBigError
    validator.validate_content = AsyncMock()
    normalizer = Mock()
    saver = AsyncMock()
    repo = Mock()

    file = Mock()
    file.filename = "video.mp4"
    db = None

    video_service = VideoService(
        validator,
        normalizer,
        saver,
        repo
    )
    with pytest.raises(VideoFileTooBigError):
        await video_service.upload_video(file, db, 1)

    validator.validate_content.assert_not_awaited()    
    validator.validate_content.assert_not_called()
    normalizer.probe.assert_not_called()
    validator.validate_metadata.assert_not_called()
    normalizer.normalize_video.assert_not_called()
    repo.create_video.assert_not_called()



@pytest.mark.asyncio
async def test_video_service_upload_returns_validation_content_error():
    validator = Mock()
    normalizer = Mock()
    saver = AsyncMock()
    repo = Mock()

    file = Mock
    file.filename = "video.mp4"
    db = None

    video_service = VideoService(
        validator,
        normalizer,
        saver,
        repo
    )

    validator.validate_size.return_value = True
    validator.validate_content.side_effect = InvalidContentError

    with pytest.raises(InvalidContentError):
        await video_service.upload_video(file, db, 1)   

    normalizer.probe.assert_not_called()
    validator.validate_metadata.assert_not_called()
    normalizer.normalize_video.assert_not_called()
    repo.create_video.assert_not_called() 

@pytest.mark.asyncio
async def test_video_service_upload_returns_validation_metadata_error():
    validator = Mock()
    normalizer = Mock()
    saver = AsyncMock()
    repo = Mock()

    file = None
    db = None

    video_service = VideoService(
        validator,
        normalizer,
        saver,
        repo
    )

    validator.validate_size.return_value = True
    validator.validate_content = AsyncMock(
        return_value = True
    )
    validator.validate_metadata.side_effect = Exception

    with pytest.raises(Exception):
        await video_service.upload_video(file, db, 1)  

    normalizer.normalize_video.assert_not_called()
    repo.create_video.assert_not_called()  

@pytest.mark.asyncio
async def test_video_service_upload_returns_created_video():
    validator = Mock()
    normalizer = Mock()
    saver = AsyncMock()
    repo = Mock()
    
    file = Mock()
    file.filename = "video.mp4"
    db = None

    validator.validate_size.return_value = True
    validator.validate_content = AsyncMock(return_value=True)
    normalizer.probe.return_value = {
        "width": 1920,
        "height": 1080,
        "duration": 60,
    }

    validator.validate_metadata.return_value = True
    normalizer.normalize_video.return_value = "/processed/video.mp4"

    created_video = Mock()
    repo.create_video.return_value = created_video

    video_service = VideoService(
        validator,
        normalizer,
        saver,
        repo
    )
    result = await video_service.upload_video(file, db, 1)

    assert result == created_video
