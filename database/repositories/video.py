from database.models import Video
from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from typing import Optional

class VideoCRUD:
    def create_video(self, db : Session, filename : str, path : str, owner_id : int):
        video = Video(filename=filename, path=path, owner_id=owner_id)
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