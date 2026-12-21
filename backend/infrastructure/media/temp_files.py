import os
import shutil
import tempfile
from pathlib import Path

from application.video_ports import UploadSource
from infrastructure.threading import run_blocking


class VideoSaver:
    async def save_temp_file(self, file: UploadSource, suffix: str = ".mp4") -> str:
        def write() -> str:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                suffix=suffix,
                delete=False,
            ) as buffer:
                shutil.copyfileobj(file.file, buffer)
                return buffer.name

        return await run_blocking(write)

    def create_temp_path(self, suffix: str) -> str:
        fd, path = tempfile.mkstemp(suffix=suffix)
        os.close(fd)
        os.unlink(path)
        return path

    def remove_temp_file(self, path: str) -> None:
        Path(path).unlink(missing_ok=True)
