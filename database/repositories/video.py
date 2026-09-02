from database.models import Video
from database.models import VideoStatus
from API.services.processing.video_state import can_transition
from sqlalchemy.orm import Session
from sqlalchemy import select, delete, update
from typing import Optional

class VideoCRUD:
    def create_video(self, db : Session, filename : str, path : str, owner_id : int, status: VideoStatus, thumbnail: str):
        video = Video(filename=filename, path=path, owner_id=owner_id, status=status, thumbnail=thumbnail)
        db.add(video)
        db.commit()
        db.refresh(video)
        
        return video

    def get_video(self, db : Session, id : int):
        return db.scalar(
            select(Video).where(Video.id == id)
        )

    def get_videos(self, db : Session, limit=1000):
        return db.scalars(
            select(Video).limit(limit)).all()

    def delete_video(self, db : Session, id : int):
        stmt = delete(Video).where(Video.id == id)

        db.execute(stmt)
        db.commit()

    def update_status(self, db: Session, id: int, old_status: VideoStatus, new_status: VideoStatus):
        stmt = update(Video).where(Video.id == id)
        if can_transition(old_status, new_status):
            updated_status = {"status": new_status}
            stmt = stmt.values(**updated_status)
            db.execute(stmt)
            db.commit()