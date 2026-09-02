from database.models import VideoStatus

ALLOWED_TRANSITIONS: dict[VideoStatus, set[VideoStatus]] = {
    VideoStatus.UPLOADED : {
        VideoStatus.PROCESSING
    },
    VideoStatus.PROCESSING : {
        VideoStatus.PROCESSED,
        VideoStatus.FAILED
    },
    VideoStatus.FAILED : {
        VideoStatus.PROCESSING
    },
    VideoStatus.PROCESSED: set()
}

def can_transition(
    current: VideoStatus,
    new: VideoStatus
):
    return new in ALLOWED_TRANSITIONS[current]

