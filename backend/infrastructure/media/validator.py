import magic

from application.video_ports import UploadSource
from domain.video_validation import validate_metadata, validate_mime_type, validate_size
from infrastructure.threading import run_blocking


class VideoValidator:
    async def validate_size(self, file: UploadSource) -> bool:
        return await run_blocking(self._validate_file_size, file)

    @staticmethod
    def _validate_file_size(file: UploadSource) -> bool:
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
        return validate_size(size)

    async def validate_content(self, file: UploadSource) -> bool:
        content = await file.read(2048)
        await file.seek(0)
        return validate_mime_type(magic.from_buffer(content, mime=True))

    validate_metadata = staticmethod(validate_metadata)
