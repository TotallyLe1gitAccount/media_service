from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from database.repositories.video import VideoCRUD
from infrastructure.threading import run_blocking


class FileService:
    def __init__(self, db: AsyncSession, repo: VideoCRUD, directory: str):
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

    def _raw_files(self) -> list[Path]:
        directory = Path(self.directory) / "raw"
        return [file_path for file_path in directory.rglob("*") if file_path.is_file()]

    async def check_files_exists_in_db(self) -> None:
        for file_path in await run_blocking(self._raw_files):
            video = await self.repo.get_video_by_raw_key(self.db, str(file_path))
            if not video:
                print(f"Would delete: {file_path}")
