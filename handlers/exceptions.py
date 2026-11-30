from fastapi import Request
from fastapi.responses import JSONResponse

from exceptions.core import AppError


async def app_error_handler(
        request: Request,
        exc: AppError
):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code}
    )

def get_exception_handlers():
    return {
      AppError: app_error_handler
    }
