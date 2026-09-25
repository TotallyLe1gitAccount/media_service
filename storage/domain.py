from typing import Protocol

class Storage(Protocol):
    def upload(self, file_path: str, key: str) -> None:
        ...

    def delete(self, key: str) -> None:
        ...

    def download(self, key: str, destination: str) -> None:
        ...

    def exists(self, key: str) -> bool:
        ...

    def get_metadata(self, key: str) -> dict:
        ...
