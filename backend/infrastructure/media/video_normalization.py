import json
import os
import subprocess

from exceptions.validation import InvalidContentError


class VideoNormalizer:
    def normalize_video(self, file_path : str,
        output_path : str,
        crf: int = 23,
        fps: int = 30,
        preset: str = "medium",
        codec: str = "libx264",
        audio_norm : bool = True,
        lufs: float = -14.0
        ):

        cmd = [
                "ffmpeg",
                "-y",
                "-i", file_path,
                "-vf", f"fps={fps}",
                "-c:v", codec,
                "-crf",str(crf),
                "-preset", preset,
            ]
        if audio_norm:
            cmd += ["-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11"]

        cmd.append(output_path)
        process = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
        )

        if process.returncode != 0:
            print("FFMPEG ERROR:\n", process.stderr)
            raise RuntimeError(process.stderr)

        return output_path

    def probe(self, file_path: str) -> dict:
        path = os.path.abspath(file_path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"File not found: {path}")

        # A structured input error is different from a missing or broken tool.
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-print_format", "json", "-show_error",
                "-show_streams", "-show_format", "-protocol_whitelist", "file", path,
            ],
            capture_output=True,
            timeout=15,
        )
        info = json.loads(result.stdout)
        if "error" in info:
            raise InvalidContentError()
        result.check_returncode()
        return info

    @staticmethod
    def check_first_frame(path: str) -> None:
        # A complete MP4 index can survive even if the entire mdat is missing.
        result = subprocess.run(
            [
                "ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
                "-threads", "1", "-i", path, "-map", "0:v:0", "-frames:v", "1",
                "-vf", "scale=1:1", "-pix_fmt", "gray", "-f", "rawvideo", "pipe:1",
            ],
            capture_output=True,
            timeout=15,
        )
        if result.returncode or not result.stdout:
            raise InvalidContentError()
