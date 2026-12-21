from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from domain.video import VideoStatus


class VideoBase(BaseModel):
    pass

class VideoCreate(VideoBase):
    pass

class VideoOut(VideoBase):
    id: int
    filename: str
    processed_path: str | None = Field(
        validation_alias=AliasChoices("processed_path", "processed_key"),
    )
    created_at: datetime
    status: VideoStatus

    model_config = ConfigDict(from_attributes=True)

class VideoResponse(BaseModel):
    data : VideoOut

class VideoListResponse(BaseModel):
    data : list[VideoOut]


class OwnedVideoOut(VideoOut):
    has_thumbnail: bool


class OwnedVideoListResponse(BaseModel):
    data: list[OwnedVideoOut]


class VideoPlayback(BaseModel):
    url: str
    expires_in: int


class VideoPlaybackResponse(BaseModel):
    data: VideoPlayback
