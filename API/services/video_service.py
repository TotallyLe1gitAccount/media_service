import os
from API.utils.path_generator import (
    generate_processed_path, 
    generate_raw_path,
    generate_thumbnail_path)
from API.services.processing.thumbnail import generate_thumbnail
from database.models import VideoStatus
from exceptions.video import VideoNotFoundError, DeletePermissionDeniedError

class VideoService:
    def __init__(self, validator, normalizer, saver, repo):
        self.validator = validator
        self.normalizer = normalizer
        self.saver = saver
        self.repo = repo
     
    async def upload_video(self, file, db, user_id):
        raw_path = generate_raw_path()
        output_path = None
        thumbnail_path = None

        await self.saver.save_file(file, raw_path)

        video = self.repo.create_video(
            db,
            file.filename,
            raw_path,
            user_id,
            VideoStatus.UPLOADED,
            None,
        )

        try:
            self.repo.update_status(db, video.id, VideoStatus.PROCESSING)

            self.validator.validate_size(file)
            await self.validator.validate_content(file)

            info = self.normalizer.probe(raw_path)
            self.validator.validate_metadata(info)

            output_path = generate_processed_path()
            final_path = self.normalizer.normalize_video(
                raw_path,
                output_path,
            )


            thumbnail_path = generate_thumbnail_path()
            generate_thumbnail(raw_path, thumbnail_path)

            self.repo.update_processed_video(
                db,
                video.id,
                final_path,
                thumbnail_path,
            )

            self.repo.update_status(db, video.id, VideoStatus.PROCESSED)

            return video

        except Exception:
            self.repo.update_status(db, video.id, VideoStatus.FAILED)
            raise
            

    def delete_video(self, db, video_id, user_id):
        video = self.repo.get_video(db, video_id)

        if user_id != video.owner_id:
            raise DeletePermissionDeniedError()

        if not video:
            raise VideoNotFoundError()

        if os.path.exists(video.raw_path):
            os.remove(video.raw_path)

        if os.path.exists(video.processed_path):
            os.remove(video.processed_path)
        
        self.repo.delete_video(db, video_id)

    def show_video(self, db, video_id):
        video = self.repo.get_video(db, video_id)
    
        if not video:
            raise VideoNotFoundError()

        return {
        "data": video
        }
    

    def show_videos(self, db):
        videos = self.repo.get_videos(db)
        return {"data": videos}
    

    def check_processed_videos_paths(self, db):
        videos = self.repo.get_processed_videos()

        for video in videos:
            if not os.path.isfile(video.raw_path):
                self.repo.update_status(db, video.id, VideoStatus.FAILED)
                continue

            if not os.path.isfile(video.processed_path):
                self.repo.update_status(db, video.id, VideoStatus.FAILED)
                continue

            continue

    #make function that checks if file path in folder lead to a video in DB, if not, delete file
    #also probably move both method to another class
            
                