from pydantic import BaseModel, ConfigDict
from datetime import datetime

class VideoBase(BaseModel):
    pass

class VideoCreate(VideoBase):
    pass

class VideoOut(VideoBase):
    id: int
    filename: str
    processed_path: str | None
    created_at: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)

class VideoResponse(BaseModel):
    data : VideoOut

class VideoListResponse(BaseModel):
    data : list[VideoOut]