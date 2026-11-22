from database.models import Video
from database.models import VideoStatus
from API.services.processing.video_state import can_transition
from sqlalchemy.orm import Session
from sqlalchemy import select, delete, update
from typing import Optional

class VideoCRUD:
    def create_video(
            self, 
            db: Session, 
            filename: str, 
            raw_key: str, 
            processed_key: str | None,
            owner_id : int, 
            status: VideoStatus, 
            thumbnail_key: str | None):
        
        video = Video(
            filename=filename, 
            raw_key=raw_key, 
            processed_key=processed_key, 
            owner_id=owner_id, 
            status=status, 
            thumbnail_key=thumbnail_key)
        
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
            result = db.execute(stmt)
            db.commit()

            return result.rowcount == 1

    def get_processed_videos(self, db: Session, limit: int = 1000):
        return db.scalars(
            select(Video).where(Video.status == VideoStatus.PROCESSED).limit(limit)).all()

    def update_processed_video(
        self,
        db: Session,
        video_id: int,
        processed_key: str,
        thumbnail_key: str,
    ):
        stmt = (
            update(Video)
            .where(Video.id == video_id)
            .values(
                processed_key=processed_key,
                thumbnail_key=thumbnail_key,
                status=VideoStatus.PROCESSED,
            )
        )

        db.execute(stmt)
        db.commit()

    def get_video_by_raw_path(self, db: Session, raw_path: str):
        return db.scalar(
            select(Video).where(Video.raw_path == raw_path)
        )

    def get_video_by_processed_path(self, db: Session, processed_key: str):
        return db.scalar(
            select(Video).where(Video.processed_key == processed_key)
        )


