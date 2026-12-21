from typing import Protocol


class Storage(Protocol):
    def upload(self, file_path: str, key: str) -> None:
        ...

    def delete(self, key: str) -> None:
        ...

    def download(self, key: str, destination: str) -> None:
        ...

    def presign_get(self, key: str, expires_in: int, content_type: str) -> str:
        ...

