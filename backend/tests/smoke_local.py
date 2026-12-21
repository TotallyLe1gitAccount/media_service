"""Run with python -m tests.smoke_local inside the local app container."""

import secrets
import subprocess
import tempfile
import time
from pathlib import Path

import httpx

from config import get_settings
from storage.storage import YandexStorage


def main():
    if get_settings().s3_endpoint_url.host != "minio":
        raise RuntimeError("Only run against local Compose")
    name = "smoke_" + secrets.token_hex(6)
    login = {"email": name + "@example.com", "password": secrets.token_urlsafe()}
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=12) as client:
        client.post(
            "/auth/register", json=dict(login, username=name)
        ).raise_for_status()
        res = client.post("/auth/login", json=login)
        res.raise_for_status()
        assert "refresh_token" not in res.json()
        assert client.get("/auth/me").json()["username"] == name
        old = client.cookies["refresh_token"]
        res = client.post("/auth/refresh")
        res.raise_for_status()
        access = {"Authorization": "Bearer " + res.json()["access_token"]}
        assert client.get("/auth/me", headers=access).status_code == 200
        assert (
            client.post(
                "/auth/refresh", headers={"Cookie": "refresh_token=" + old}
            ).status_code
            == 401
        )
        print("Login, cookie, rotation, replay, bearer OK", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "smoke.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=size=320x240:rate=25",
                    "-t",
                    "2",
                    "-c:v",
                    "libx264",
                    str(path),
                ],
                check=True,
            )
            response = client.post(
                "/videos/upload",
                files={"file": (path.name, path.read_bytes(), "video/mp4")},
            )
        response.raise_for_status()
        video = response.json()["data"]
        url = f"/videos/{video['id']}"
        for _ in range(60):
            video = client.get(url).json()["data"]
            if video["status"] in ("failed", "processed"):
                break
            time.sleep(1)
        assert video["status"] == "processed", video
        storage = YandexStorage()
        prefix = video["processed_path"].rsplit("/", 1)[0] + "/"

        def keys():
            return {
                item["Key"][len(prefix) :]
                for item in storage.client.list_objects_v2(
                    Bucket=storage.bucket_name, Prefix=prefix
                ).get("Contents", [])
            }

        assert keys() == {"raw.mp4", "processed.mp4", "thumbnail.png"}, keys()
        print("Celery, FFmpeg and three S3 objects OK", flush=True)
        client.delete(url).raise_for_status()
        assert client.get(url).status_code == 404
        assert client.post("/auth/logout").status_code == 204
        assert client.get("/auth/me", headers=access).status_code == 401
        assert not client.cookies
        for _ in range(65):
            if not keys():
                break
            time.sleep(1)
        assert not keys()
        print("Logout, database deletion and S3 cleanup OK")


if __name__ == "__main__":
    main()
