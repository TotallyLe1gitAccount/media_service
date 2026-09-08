import os
from pathlib import Path

class FileService:
    def __init__(self, repo, directory : str):
        self.repo = repo
        self.directory = directory

    def check_files_property(self):
        directory = Path(self.directory)

        for file_path in directory.rglob("*"):
            if not file_path.is_file():
                continue

            if file_path.suffix.lower() not in {".mp4", ".png"}:
                print(f"Would delete: {file_path}")



    def check_files_exists_in_db(self, db):
        directory = Path(self.directory) / "raw"

        for file_path in directory.rglob("*"):
            if not file_path.is_file():
                continue

            video = self.repo.get_video_by_raw_path(
                db=db,
                raw_path=str(file_path),
            )

            if not video:
                print(f"Would delete: {file_path}")
        

