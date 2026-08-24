from database.models import Video
from sqlalchemy.orm import Session

class VideoCRUD:
    def create_video(self, db : Session, filename : str, path : str, owner_id : int):
        video = Video(filename=filename, path=path, owner_id=owner_id)
        db.add(video)
        db.commit()
        db.refresh(video)
        
        return video

    def get_video(self, db : Session, video_id : int):
        return db.query(Video).filter(Video.id == video_id).first()

    def get_all_videos(self, db : Session):
        return db.query(Video).all()

    def delete_video(self, db : Session, video_id : int):
        video = self.get_video(db, video_id)
        if video:
            db.delete(video)
            db.commit()

        return video