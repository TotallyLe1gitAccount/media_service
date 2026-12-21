from infrastructure.threading import run_blocking
from storage.domain import Storage


class ThreadedVideoStorage:
    def __init__(self, storage: Storage):
        self.storage = storage

    async def upload(self, path: str, key: str) -> None:
        await run_blocking(self.storage.upload, path, key)

    async def download(self, key: str, destination: str) -> None:
        await run_blocking(self.storage.download, key, destination)

    async def delete(self, key: str) -> None:
        await run_blocking(self.storage.delete, key)

    async def presign_get(self, key: str, expires_in: int, content_type: str) -> str:
        return await run_blocking(self.storage.presign_get, key, expires_in, content_type)
