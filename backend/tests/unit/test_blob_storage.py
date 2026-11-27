from pathlib import Path

import pytest

from book_studio.assets.infrastructure.local_blob_storage import (
    InvalidBlobKeyError,
    LocalBlobStorage,
)


def test_roundtrip(tmp_path: Path) -> None:
    store = LocalBlobStorage(tmp_path)
    store.put("ws/pub/a/0001", b"data", "image/png")
    assert store.exists("ws/pub/a/0001")
    assert store.get("ws/pub/a/0001") == b"data"
    store.delete("ws/pub/a/0001")
    assert not store.exists("ws/pub/a/0001")


@pytest.mark.parametrize(
    "key", ["../escape", "a/../../etc/passwd", "/abs", "a//b", "a/./b", "", "a\\b", "a/b/.."]
)
def test_rejects_keys_that_could_escape(tmp_path: Path, key: str) -> None:
    store = LocalBlobStorage(tmp_path / "root")
    with pytest.raises(InvalidBlobKeyError):
        store.put(key, b"x", "text/plain")


def test_no_temp_files_left_behind(tmp_path: Path) -> None:
    store = LocalBlobStorage(tmp_path)
    store.put("ws/x", b"1", "text/plain")
    assert [p.name for p in (tmp_path / "ws").iterdir()] == ["x"]
