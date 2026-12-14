from exceptions.core import AppError


class VideoNotFoundError(AppError):
    status_code = 404
    code = "video_not_found"


class DeletePermissionDeniedError(AppError):
    status_code = 403
    code = "permissions_denied"


class VideoQueueUnavailableError(AppError):
    status_code = 503
    code = "video_queue_unavailable"


class InvalidStatusTransition(AppError):
    pass