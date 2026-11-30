import tempfile
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from infrastructure.media.temp_files import VideoSaver


@pytest.mark.asyncio
async def test_file_creates_file(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    content = b"this is a test"
    file = Mock(file=BytesIO(content))

    path = Path(await VideoSaver().save_temp_file(file))

    assert path.parent == tmp_path
    assert path.suffix == ".mp4"
    assert path.read_bytes() == content
