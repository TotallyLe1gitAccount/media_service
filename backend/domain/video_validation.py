from exceptions.validation import (
    FpsTooHighError,
    FpsTooLowError,
    InvalidContentError,
    InvalidContentTypeError,
    ResolutionTooHighError,
    ResolutionTooLowError,
    VideoFileTooBigError,
    VideoStreamNotFoundError,
    VideoTooLongError,
    VideoTooShortError,
)

MAX_FILE_SIZE = 100 * 1024 * 1024
ALLOWED_MIME_TYPES = {"video/mp4", "video/webm"}


def validate_size(size: int) -> bool:
    if size > MAX_FILE_SIZE:
        raise VideoFileTooBigError()
    return True


def validate_mime_type(mime_type: str) -> bool:
    if mime_type not in ALLOWED_MIME_TYPES:
        raise InvalidContentError()
    return True


def validate_metadata(info: dict) -> bool:
    streams = info.get("streams", [])
    format_info = info.get("format", {})

    video_stream = None
    for stream in streams:
        if stream.get("codec_type") == "video":
            video_stream = stream

    if not video_stream:
        raise VideoStreamNotFoundError()

    if video_stream.get("codec_name") != "h264":
        raise InvalidContentTypeError()

    width = video_stream.get("width", 0)
    height = video_stream.get("height", 0)

    if width > 1920 or height > 1080:
        raise ResolutionTooHighError()
    if width <= 0 or height <= 0:
        raise ResolutionTooLowError()

    try:
        num, den = map(int, video_stream.get("avg_frame_rate", "0/1").split("/"))
        fps = num / den if den else 0
    except Exception:
        fps = 0

    if fps > 60:
        raise FpsTooHighError()
    if fps <= 0:
        raise FpsTooLowError()

    try:
        duration = float(format_info.get("duration", 0))
    except (TypeError, ValueError):
        raise InvalidContentError() from None

    if duration > 600:
        raise VideoTooLongError()
    if duration <= 0:
        raise VideoTooShortError()

    return True
