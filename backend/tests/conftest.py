from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from book_studio.bootstrap import Runtime, build_runtime
from book_studio.config import Settings
from book_studio.main import create_app

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        blob_root=tmp_path / "blobs",
        sse_poll_seconds=0.01,
        max_upload_bytes=1024,
    )


@pytest.fixture
def runtime(settings: Settings) -> Runtime:
    return build_runtime(settings)


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def word_search(client: TestClient) -> dict[str, object]:
    res = client.post("/api/publications", json={"kind": "word_search", "title": "Frutas"})
    assert res.status_code == 201, res.text
    body: dict[str, object] = res.json()
    return body
