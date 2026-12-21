from io import BytesIO
from unittest.mock import patch

import pytest
from starlette.datastructures import UploadFile

from domain.video_validation import MAX_FILE_SIZE
from exceptions.validation import (
    FpsTooHighError,
    InvalidContentError,
    InvalidContentTypeError,
    ResolutionTooHighError,
    ResolutionTooLowError,
    VideoFileTooBigError,
    VideoStreamNotFoundError,
    VideoTooLongError,
    VideoTooShortError,
)
from infrastructure.media.validator import VideoValidator


def video_update(duration=120.5, **video_updates):
    video = {
            "codec_type": "video",
            "codec_name": "h264",
            "width": 1920,
            "height": 1080,
            "avg_frame_rate": "60/1",
    }
    video.update(video_updates)

    return {
        "streams": [video],
        "format": {"duration": duration}
    }

def make_upload_file(size: int):
    return UploadFile(
        filename="test.mp4",
        file=BytesIO(b"a" * size),
    )

@pytest.fixture
def mock_service():
    return VideoValidator()

#SIZE TESTS 
@pytest.mark.asyncio
@pytest.mark.parametrize("size", [
    1024,
    0,
    MAX_FILE_SIZE
])
async def test_validate_file_size(mock_service, size):
    file = make_upload_file(size)
    result = await mock_service.validate_size(file)

    assert result is True

@pytest.mark.asyncio
async def test_validate_file_size_too_large(mock_service):
    file = make_upload_file(MAX_FILE_SIZE + 1)

    with pytest.raises(VideoFileTooBigError):
        await mock_service.validate_size(file)

#CONTENT TESTS
@pytest.mark.asyncio
@patch("infrastructure.media.validator.magic.from_buffer")
async def test_validate_file_content(mock_magic, mock_service):
    mock_magic.return_value = "video/mp4"

    file = make_upload_file(2048)
    result = await mock_service.validate_content(file)

    assert result

    mock_magic.return_value = "text/plain"
    file.file.seek(0)

    with pytest.raises(InvalidContentError): 
        await mock_service.validate_content(file)

#METADATA TESTS
@pytest.mark.parametrize("info, exception", [
    (video_update(), None),
    (video_update(codec_type="unsupported_codec"), VideoStreamNotFoundError),
    (video_update(codec_name="unknown_type"), InvalidContentTypeError),
    (video_update(width=0), ResolutionTooLowError),
    (video_update(height=0), ResolutionTooLowError),
    (video_update(width=10921), ResolutionTooHighError),
    (video_update(height=10080), ResolutionTooHighError),
    (video_update(avg_frame_rate="30/1"), None),
    (video_update(avg_frame_rate="10000/1"), FpsTooHighError),
    (video_update(duration=100000), VideoTooLongError),
    (video_update(duration=-1), VideoTooShortError),
])
def test_validate_metadata(mock_service, info, exception):
    if exception:
        with pytest.raises(exception):
            mock_service.validate_metadata(info)
    else:
        assert mock_service.validate_metadata(info) is True