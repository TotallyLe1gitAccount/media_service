from infrastructure.media.thumbnail import generate_thumbnail
from infrastructure.media.video_normalization import VideoNormalizer
from infrastructure.threading import run_blocking


class FFmpegProcessor:
    def __init__(self):
        self.normalizer = VideoNormalizer()

    async def probe(self, path: str) -> dict:
        return await run_blocking(self.normalizer.probe, path)

    async def check_first_frame(self, path: str) -> None:
        await run_blocking(self.normalizer.check_first_frame, path)

    async def normalize_video(self, source: str, destination: str) -> str:
        return await run_blocking(self.normalizer.normalize_video, source, destination)

    async def generate_thumbnail(self, source: str, destination: str) -> str:
        return await run_blocking(generate_thumbnail, source, destination)
