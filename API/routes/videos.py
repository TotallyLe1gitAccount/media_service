from typing import Annotated
from API.core.dependencies import get_video_service, get_video_repo
from fastapi import APIRouter, UploadFile, HTTPException, File, Depends, status
from database.core import get_db
from sqlalchemy.orm import Session
from database.repositories.video import VideoCRUD as VideoRepo
from API.services.video_service import VideoService, VideoNotFoundError, VideoOwnerNotFoundError, DeletePermissionDeniedError
from API.core.schemas.video_schemas import VideoResponse, VideoListResponse
from API.core.schemas.api_schemas import ApiResponse
from database.models import User
from auth.dependencies import get_current_user

router = APIRouter(prefix='/videos')

@router.get('/', status_code=200, response_model=VideoListResponse)
def show_videos(
    db: Annotated[Session, Depends(get_db)], 
    service: Annotated[VideoService, Depends(get_video_service)]
    ):
    return service.show_videos(db)

@router.get('/{video_id}', status_code=200, response_model=VideoResponse)
def show_video(
    video_id: int, 
    db: Annotated[Session, Depends(get_db)], 
    service: Annotated[VideoService, Depends(get_video_service)]
    ):
    try:
        return service.show_video(db, video_id)

    except VideoNotFoundError:
        raise HTTPException(
            status_code=404, 
            detail="video not found")


@router.post('/upload', status_code=201, response_model=VideoResponse)
async def upload_video( 
    db: Annotated[Session, Depends(get_db)],
    service: Annotated[VideoService, Depends(get_video_service)],
    user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(...),
    ):
    video = await service.upload_video(file, db, user.id)
    return {"data" : video}


@router.delete('/{video_id}', response_model=ApiResponse)
def del_video(
    service : Annotated[VideoService, Depends(get_video_service)],
    video_id: int, 
    db: Annotated[Session, Depends(get_db)], 
    user: Annotated[User, Depends(get_current_user)]
    ):
    try:
        service.delete_video(db, video_id, user.id)

        return {"data": "deleted"}

    except VideoNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="video not found")

    except DeletePermissionDeniedError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="you don't have permissions to delete this video"
        )