from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from book_studio.config import Settings
from tests.conftest import PNG


def _upload(
    client: TestClient,
    data: bytes = PNG,
    content_type: str = "image/png",
    publication_id: str | None = None,
) -> Any:
    form = {"publication_id": publication_id} if publication_id else {}
    return client.post("/api/assets", files={"file": ("p.png", data, content_type)}, data=form)


def test_upload_creates_revision_with_provenance(client: TestClient) -> None:
    res = _upload(client)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["asset"]["media_type"] == "image"
    assert body["revision"]["number"] == 1
    assert body["revision"]["provenance"]["source"] == "upload"
    assert body["revision"]["byte_size"] == len(PNG)


def test_revision_content_is_served_safely(client: TestClient) -> None:
    rid = _upload(client).json()["revision"]["id"]
    res = client.get(f"/api/assets/revisions/{rid}/content")
    assert res.status_code == 200
    assert res.content == PNG
    assert res.headers["content-type"] == "image/png"
    assert res.headers["x-content-type-options"] == "nosniff"


def test_rejects_unsupported_type(client: TestClient) -> None:
    res = _upload(client, b"<svg/>", "image/svg+xml")
    assert res.status_code == 422


def test_rejects_spoofed_content(client: TestClient) -> None:
    res = _upload(client, b"<html>not a png</html>", "image/png")
    assert res.status_code == 422


def test_rejects_oversized_upload(client: TestClient) -> None:
    res = _upload(client, PNG + b"\x00" * 2048)  # limit is 1 KiB in tests
    assert res.status_code == 422


def test_unknown_revision_is_404(client: TestClient) -> None:
    assert client.get("/api/assets/revisions/nope/content").status_code == 404


def test_block_points_to_revision(client: TestClient, word_search: dict[str, Any]) -> None:
    pub_id = word_search["id"]
    rev = _upload(client, publication_id=pub_id).json()["revision"]
    page = client.post(f"/api/sections/{word_search['sections'][0]['id']}/pages", json={}).json()
    block = client.post(
        f"/api/pages/{page['id']}/blocks", json={"type": "image", "revision_id": rev["id"]}
    ).json()
    assert block["asset_id"] == rev["asset_id"]

    other = _upload(client).json()["revision"]  # different asset
    res = client.patch(f"/api/blocks/{block['id']}", json={"revision_id": other["id"]})
    assert res.status_code == 422


def test_revision_of_other_publication_is_rejected(
    client: TestClient, word_search: dict[str, Any]
) -> None:
    other_pub = client.post("/api/publications", json={"kind": "crossword", "title": "C"}).json()
    rev = _upload(client, publication_id=other_pub["id"]).json()["revision"]
    page = client.post(f"/api/sections/{word_search['sections'][0]['id']}/pages", json={}).json()
    res = client.post(
        f"/api/pages/{page['id']}/blocks", json={"type": "image", "revision_id": rev["id"]}
    )
    assert res.status_code == 422


def test_deleting_publication_purges_blobs(
    client: TestClient, settings: Settings, word_search: dict[str, Any]
) -> None:
    pub_id = word_search["id"]
    _upload(client, publication_id=pub_id)
    blobs = [p for p in Path(settings.blob_root).rglob("*") if p.is_file()]
    assert len(blobs) == 1
    client.delete(f"/api/publications/{pub_id}")
    assert not blobs[0].exists()
