from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile
from fastapi.responses import RedirectResponse

from API.core.dependencies import get_video_job_queue, get_video_service
from API.core.schemas.api_schemas import ApiResponse
from API.core.schemas.video_schemas import (
    OwnedVideoListResponse,
    VideoListResponse,
    VideoPlaybackResponse,
    VideoResponse,
)
from application.auth_ports import UserAccount
from application.video import PLAYBACK_URL_TTL_SECONDS, VideoService
from application.video_ports import VideoJobQueue
from auth.dependencies import get_current_user

router = APIRouter(prefix="/videos")


@router.get("/", status_code=200, response_model=VideoListResponse)
async def show_videos(
    response: Response,
    service: Annotated[VideoService, Depends(get_video_service)],
    user: Annotated[UserAccount, Depends(get_current_user)],
):
    response.headers["Cache-Control"] = "private, no-store"
    return {"data": await service.show_owned_videos(user.id)}


@router.get("/mine", response_model=OwnedVideoListResponse)
async def show_owned_videos(
    response: Response,
    service: Annotated[VideoService, Depends(get_video_service)],
    user: Annotated[UserAccount, Depends(get_current_user)],
):
    response.headers["Cache-Control"] = "private, no-store"
    return {"data": await service.show_owned_videos(user.id)}


@router.get("/{video_id}/playback", response_model=VideoPlaybackResponse)
async def playback_video(
    video_id: int,
    response: Response,
    service: Annotated[VideoService, Depends(get_video_service)],
    user: Annotated[UserAccount, Depends(get_current_user)],
):
    url = await service.playback_url(video_id, user.id)
    response.headers["Cache-Control"] = "private, no-store"
    return {"data": {"url": url, "expires_in": PLAYBACK_URL_TTL_SECONDS}}


@router.get("/{video_id}/thumbnail", response_class=RedirectResponse)
async def show_thumbnail(
    video_id: int,
    service: Annotated[VideoService, Depends(get_video_service)],
    user: Annotated[UserAccount, Depends(get_current_user)],
):
    url = await service.thumbnail_url(video_id, user.id)
    return RedirectResponse(url, headers={"Cache-Control": "private, no-store"})


@router.get("/{video_id}", status_code=200, response_model=VideoResponse)
async def show_video(
    video_id: int,
    response: Response,
    service: Annotated[VideoService, Depends(get_video_service)],
    user: Annotated[UserAccount, Depends(get_current_user)],
):
    response.headers["Cache-Control"] = "private, no-store"
    return {"data": await service.show_video(video_id, user.id)}


@router.post("/upload", status_code=201, response_model=VideoResponse)
async def upload_video(
    service: Annotated[VideoService, Depends(get_video_service)],
    user: Annotated[UserAccount, Depends(get_current_user)],
    queue: Annotated[VideoJobQueue, Depends(get_video_job_queue)],
    file: UploadFile = File(...),
):
    return {"data": await service.upload_video(file, user.id, queue)}


@router.delete("/{video_id}", response_model=ApiResponse)
async def del_video(
    service: Annotated[VideoService, Depends(get_video_service)],
    video_id: int,
    user: Annotated[UserAccount, Depends(get_current_user)],
):
    await service.delete_video(video_id, user.id)
    return {"data": "deleted"}
