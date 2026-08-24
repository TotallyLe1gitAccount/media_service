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

from exceptions.video import (
    VideoNotFoundError, 
    DeletePermissionDeniedError
)

from exceptions.auth import (
    UserAlreadyExistsError, 
    InvalidUserOrPasswordError)

from fastapi import Request, status
from fastapi.responses import JSONResponse

#VALIDATION HANDLERS
async def video_stream_not_found_handler(
    request: Request,
    exc: VideoStreamNotFoundError
):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"code": "video_stream_not_found"}
    )

async def invalid_content_type_handler(
    request: Request,
    exc: InvalidContentTypeError
):
    return JSONResponse(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        content={"code": "unsupported_type"}
    )

async def resolution_too_high_handler(
    request: Request,
    exc: ResolutionTooHighError
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "resolution_too_high"}
    )

async def resolution_too_low_handler(
    request: Request,
    exc: ResolutionTooLowError
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "resolution_too_low"}
    )

async def fps_too_high_handler(
    request: Request,
    exc: FpsTooHighError 
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "fps_too_high"}
    )

async def fps_too_low_handler(
    request: Request,
    exc: FpsTooLowError
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "fps_too_low"}
    )

async def video_too_short_handler(
    request: Request,
    exc: VideoTooShortError
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "video_too_short"}
    )

async def video_too_long_handler(
    request: Request,
    exc: VideoTooLongError
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "video_too_long"}
    )

async def video_file_too_big_handler(
    request: Request,
    exc: VideoFileTooBigError
):
    return JSONResponse(
        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        content={"code": "video_file_too_big"}
    )

async def invalid_content_handler(
    request: Request,
    exc: InvalidContentError
):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "invalid_content"}
    )

#VIDEO HANDLERS
def video_not_found_handler(
    request: Request,
    exc: VideoNotFoundError
):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="video not found"
    )

def delete_permission_denied_handler(
    request: Request,
    exc: DeletePermissionDeniedError
):
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="you don't have permissions to delete this video"
    )

#AUTH
async def user_already_exists_handler(
    request: Request,
    exc: UserAlreadyExistsError
):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, 
        detail="User already exists"
        )

async def invalid_user_or_password_handler(
    request: Request,
    exc: InvalidUserOrPasswordError
):
    return  JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED, 
        detail="Invalid email or password")


def get_exception_handlers():
    return {
        #VALIDATION
        VideoStreamNotFoundError: video_stream_not_found_handler,
        InvalidContentTypeError: invalid_content_type_handler,
        ResolutionTooHighError: resolution_too_high_handler,
        ResolutionTooLowError: resolution_too_low_handler,
        FpsTooHighError: fps_too_high_handler,
        FpsTooLowError: fps_too_low_handler,
        VideoTooShortError: video_too_short_handler,
        VideoTooLongError: video_too_long_handler,
        VideoFileTooBigError: video_file_too_big_handler,
        InvalidContentError: invalid_content_handler,

        #VIDEO
        VideoNotFoundError: video_not_found_handler,
        DeletePermissionDeniedError: delete_permission_denied_handler,

        #AUTH
        UserAlreadyExistsError: user_already_exists_handler,
        InvalidUserOrPasswordError: invalid_user_or_password_handler
    }
