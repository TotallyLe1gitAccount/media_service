from fastapi import APIRouter, Depends, File, UploadFile

from API.core.dependencies import get_file_service
from infrastructure.media.maintenance import FileService
from infrastructure.threading import run_blocking

router = APIRouter(prefix="/debug")


@router.post("/upload")
def get_content_type(file: UploadFile = File(...)):
    return {
        "filename": file.filename,
        "content-type": file.content_type,
    }


@router.post("/check")
async def check_files(service: FileService = Depends(get_file_service)):
    await run_blocking(service.check_files_property)
    await service.check_files_exists_in_db()
