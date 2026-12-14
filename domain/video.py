from enum import StrEnum


class VideoStatus(StrEnum):
    PROCESSING = "processing"
    UPLOADED = "uploaded"
    PROCESSED = "processed"
    FAILED = "failed"


ALLOWED_TRANSITIONS: dict[VideoStatus, set[VideoStatus]] = {
    VideoStatus.UPLOADED: {VideoStatus.PROCESSING, VideoStatus.FAILED},
    VideoStatus.PROCESSING: {VideoStatus.PROCESSED, VideoStatus.FAILED},
    VideoStatus.FAILED: {VideoStatus.PROCESSING},
    VideoStatus.PROCESSED: set(),
}


def can_transition(current: VideoStatus, new: VideoStatus) -> bool:
    return new in ALLOWED_TRANSITIONS[current]
