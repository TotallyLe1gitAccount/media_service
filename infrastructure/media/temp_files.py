import os
import shutil
import tempfile
from pathlib import Path

from application.video_ports import UploadSource, VideoIdentity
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

    async def delete_local_files(self, video: VideoIdentity) -> None:
        def remove_local_files() -> None:
            # The legacy delete path still expects the pre-migration attributes.
            raw_path = getattr(video, "raw_path")
            if os.path.exists(raw_path):
                os.remove(raw_path)

            processed_path = getattr(video, "processed_path")
            if os.path.exists(processed_path):
                os.remove(processed_path)

        await run_blocking(remove_local_files)
