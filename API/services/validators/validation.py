import magic
from exceptions.validation import (
    VideoStreamNotFoundError,
    InvalidContentError,
    InvalidContentTypeError,
    ResolutionTooLowError,
    ResolutionTooHighError,
    FpsTooLowError,
    FpsTooHighError,
    VideoTooShortError,
    VideoTooLongError,
    VideoFileTooBigError)

MAX_FILE_SIZE = 100 * 1024 * 1024
ALLOWED_MIME_TYPES = {
        "video/mp4",
        "video/webm",
    }

class VideoValidator:
    def validate_metadata(self, info : dict) -> tuple[bool, dict[str , str]]:
        streams = info.get("streams", [])
        format_info = info.get("format", {})

        video_stream = None

        for s in streams:
            if s.get("codec_type") == "video":
                video_stream = s


        if not video_stream:
            raise VideoStreamNotFoundError()
        
        if video_stream.get("codec_name") != "h264":
            raise InvalidContentTypeError()
        
        width = video_stream.get("width", 0)
        height = video_stream.get("height", 0)

        if width > 1920 or height > 1080:
            raise ResolutionTooHighError()
        elif width <= 0 or height <= 0:
            raise ResolutionTooLowError()
        
        try:
            num, den = map(int, video_stream.get("avg_frame_rate", "0/1").split("/"))
            fps = num / den if den else 0
        except:
            fps = 0

        if fps > 60:
            raise FpsTooHighError()
        elif fps <= 0:
            raise FpsTooLowError()
        
        duration = float(format_info.get("duration", 0))

        if duration > 600:
            raise VideoTooLongError()
        elif duration <= 0:
            raise VideoTooShortError()
        
        return True

    def validate_size(self, file) -> tuple[bool, dict[str, str]]:
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)

        proper_size = size <= MAX_FILE_SIZE
        if not proper_size:
            raise VideoFileTooBigError()
        
        return True

    async def validate_content(self, file) -> tuple[bool, dict[str, str]]:
        content = await file.read(2048)
        await file.seek(0)

        proper_content = magic.from_buffer(content, mime=True) in ALLOWED_MIME_TYPES
        if not proper_content:
            raise InvalidContentError()
        
        return True
        
    


