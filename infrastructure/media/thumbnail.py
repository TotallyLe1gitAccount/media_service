import os
import subprocess


def generate_thumbnail(
    file_path: str,
    output_path: str,
) -> str:
    file_path = os.path.abspath(file_path)
    output_path = os.path.abspath(output_path)

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    subprocess.run(
        [
            "ffmpeg",
            "-i", file_path,
            "-vf", "thumbnail=300",
            "-frames:v", "1",
            output_path,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )

    return output_path