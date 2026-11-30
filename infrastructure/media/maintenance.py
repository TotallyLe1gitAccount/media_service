import os
from pathlib import Path

from sqlalchemy.orm import Session

from database.repositories.video import VideoCRUD
from domain.video import VideoStatus


class FileService:
    def __init__(self, db: Session, repo: VideoCRUD, directory: str):
        self.db = db
        self.repo = repo
        self.directory = directory

    def check_files_property(self):
        directory = Path(self.directory)

        for file_path in directory.rglob("*"):
            if not file_path.is_file():
                continue

            if file_path.suffix.lower() not in {".mp4", ".png"}:
                print(f"Would delete: {file_path}")

    def check_files_exists_in_db(self):
        directory = Path(self.directory) / "raw"

        for file_path in directory.rglob("*"):
            if not file_path.is_file():
                continue

            video = self.repo.get_video_by_raw_path(
                db=self.db,
                raw_path=str(file_path),
            )
            if not video:
                print(f"Would delete: {file_path}")

    def check_processed_videos_paths(self, db):
        videos = self.repo.get_processed_videos()

        for video in videos:
            if not os.path.isfile(video.raw_path):
                self.repo.update_status(db, video.id, VideoStatus.FAILED)
                continue

            if not os.path.isfile(video.processed_path):
                self.repo.update_status(db, video.id, VideoStatus.FAILED)
                continue
