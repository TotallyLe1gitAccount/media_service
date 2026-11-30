from exceptions.core import AppError


class VideoStreamNotFoundError(AppError):
    status_code = 404
    code = "video_stream_not_found"

class InvalidContentError(AppError):
    status_code = 400
    code = "invalid_content"

class InvalidContentTypeError(AppError):
    status_code = 415
    code = "unsupported_type"

class ResolutionTooHighError(AppError):
    status_code = 400
    code = "resolution_too_high"

class ResolutionTooLowError(AppError):
    status_code = 400
    code = "resolution_too_low"

class FpsTooHighError(AppError):
    status_code = 400
    code = "fps_too_high"

class FpsTooLowError(AppError):
    status_code = 400
    code = "fps_too_low"

class VideoTooLongError(AppError):
    status_code = 400
    code = "video_too_short"

class VideoTooShortError(AppError):
    status_code = 400
    code = "video_too_long"

class VideoFileTooBigError(AppError):
    status_code = 413
    code = "video_file_too_big"