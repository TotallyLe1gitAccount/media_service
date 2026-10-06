import anyio
import tempfile
import shutil
import os

class VideoSaver:
    async def save_temp_file(self, file, suffix: str = ".mp4") -> str:
        def _write():
            with tempfile.NamedTemporaryFile(
                mode="wb",
                suffix=suffix,
                delete=False,
            ) as buffer:
                shutil.copyfileobj(file.file, buffer)
                return buffer.name

        return await anyio.to_thread.run_sync(_write)

    def create_temp_path(self, suffix: str) -> str:
        fd, path = tempfile.mkstemp(suffix=suffix)
        os.close(fd)
        os.unlink(path)
        return path