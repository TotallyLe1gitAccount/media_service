import os
from API.utils.path_generator import (
    generate_processed_path, 
    generate_raw_path,
    generate_thumbnail_path)
from API.services.thumbnail import generate_thumbnail
from exceptions.video import VideoNotFoundError, DeletePermissionDeniedError

class VideoService:
    def __init__(self, validator, normalizer, saver, repo):
        self.validator = validator
        self.normalizer = normalizer
        self.saver = saver
        self.repo = repo
     
    async def upload_video(self, file, db, user_id):
        path = generate_raw_path()

        self.validator.validate_size(file)
        await self.validator.validate_content(file)

        await self.saver.save_file(file, path) 

        info = self.normalizer.probe(path)

        self.validator.validate_metadata(info)

        output_path = generate_processed_path()
        final_path = self.normalizer.normalize_video(path, output_path)

        thumbnail_path = generate_thumbnail_path()
        generate_thumbnail(path, thumbnail_path)
        
        return self.repo.create_video(db, file.filename, final_path, user_id)

    def delete_video(self, db, video_id, user_id):
        video = self.repo.get_video(db, video_id)

        if user_id != video.owner_id:
            raise DeletePermissionDeniedError()

        if not video:
            raise VideoNotFoundError()

        if os.path.exists(video.path):
            os.remove(video.path)
        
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