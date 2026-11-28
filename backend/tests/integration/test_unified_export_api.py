"""Integration tests for unified export, preflight, cover geometry and cover across studios."""

from __future__ import annotations

import io
from typing import Any

from fastapi.testclient import TestClient
from PIL import Image

from book_studio.shared.ids import WorkspaceId
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio.comics import pipeline as comics_pipeline
from book_studio.studio.comics.book import ComicStore, comic_provenance
from book_studio.studio.prose import pipeline as prose_pipeline
from book_studio.studio.prose.book import ProseStore, prose_provenance
from book_studio.studio.puzzles import pipeline as puzzles_pipeline
from book_studio.studio.puzzles.book import PuzzleStore, puzzle_provenance

LOCAL_WORKSPACE = WorkspaceId("local")


def _sample_png(size: tuple[int, int] = (900, 1200)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, (240, 236, 224)).save(buf, format="PNG")
    return buf.getvalue()


def _create_pub(client: TestClient, kind: str, title: str) -> str:
    res = client.post(
        "/api/publications",
        json={"kind": kind, "title": title, "language": "pt-BR"},
    )
    assert res.status_code == 201, res.text
    pub_id: str = res.json()["id"]
    return pub_id


def _assert_preflight_contract(data: dict[str, Any]) -> None:
    expected = {
        "physical_pages",
        "print_pages",
        "profile",
        "profile_name",
        "gutter_mm",
        "adjusted_pages",
        "off_standard_pages",
        "interior_errors",
        "errors",
        "warnings",
    }
    assert expected <= set(data.keys())


def _assert_geometry_contract(data: dict[str, Any]) -> None:
    expected = {
        "profile",
        "profile_name",
        "pages",
        "paper",
        "has_spine",
        "spine_mm",
        "spine_text",
        "bleed_mm",
        "total_w_mm",
        "total_h_mm",
        "cover_ready",
        "pdfx_available",
    }
    assert expected <= set(data.keys())


def test_puzzles_papercraft_unified_export_endpoints_and_pdfs(client: TestClient) -> None:
    pub_id = _create_pub(client, "papercraft", "Papel em Forma: Cubos e Pirâmides")

    book_res = client.get(f"/api/puzzles/{pub_id}")
    assert book_res.status_code == 200
    body = book_res.json()
    assert "cover" in body and body["cover"]["revision_id"] is None
    assert "synopsis" in body

    pf = client.get(f"/api/puzzles/{pub_id}/preflight")
    assert pf.status_code == 200
    _assert_preflight_contract(pf.json())
    assert pf.json()["errors"]  # sem páginas nem capa

    geo = client.get(f"/api/puzzles/{pub_id}/cover-geometry")
    assert geo.status_code == 200
    _assert_geometry_contract(geo.json())
    assert geo.json()["cover_ready"] is False

    cov = client.put(
        f"/api/puzzles/{pub_id}/cover",
        json={"title": "Papel em Forma", "prompt": "Capa geométrica limpa"},
    )
    assert cov.status_code == 200
    assert cov.json()["title"] == "Papel em Forma"

    # Enqueue cover and standardized export jobs
    j_cov = client.post(f"/api/puzzles/{pub_id}/jobs/cover", json={})
    assert j_cov.status_code == 200
    assert j_cov.json()["type"] == "puzzles.cover"

    j_exp = client.post(f"/api/puzzles/{pub_id}/jobs/export", json={"what": "book"})
    assert j_exp.status_code == 200
    assert j_exp.json()["type"] == "puzzles.export"

    # Add a page + synthetic cover and verify reading PDF + wrap cover PDF generation
    page_res = client.post(f"/api/puzzles/{pub_id}/pages", json={"title": "Cubo #1"})
    assert page_res.status_code == 200
    page_id = page_res.json()["id"]

    runtime = client.app.state.runtime  # type: ignore[attr-defined]
    store = PuzzleStore(runtime, LOCAL_WORKSPACE, pub_id)
    book = store.load()
    page = book.page(page_id)
    png = _sample_png()
    p_rev = store.put_png_bytes(png, "p1.png", puzzle_provenance(GeneratorSource.PROCEDURAL))
    store.set_page_images(page, p_rev, p_rev)
    page.status = "done"
    store.save_page(page)

    c_rev = store.put_png_bytes(png, "cover.png", puzzle_provenance(GeneratorSource.UPLOAD))
    store.set_cover_art(book.cover, c_rev)
    book.cover.status = "done"
    store.save_cover(book.cover)

    book = store.load()
    reading_rev = puzzles_pipeline.export_pdf(store, book, what="book")
    assert store.read(reading_rev).startswith(b"%PDF-")

    cover_rev = puzzles_pipeline.export_cover(store, book)
    assert store.read(cover_rev).startswith(b"%PDF-")


def test_comics_unified_export_endpoints_and_pdfs(client: TestClient) -> None:
    pub_id = _create_pub(client, "manga", "Crônicas da Lanterna")

    book_res = client.get(f"/api/comics/{pub_id}")
    assert book_res.status_code == 200
    assert "cover" in book_res.json()
    assert "synopsis" in book_res.json()

    pf = client.get(f"/api/comics/{pub_id}/preflight")
    assert pf.status_code == 200
    _assert_preflight_contract(pf.json())

    geo = client.get(f"/api/comics/{pub_id}/cover-geometry")
    assert geo.status_code == 200
    _assert_geometry_contract(geo.json())

    cov = client.put(f"/api/comics/{pub_id}/cover", json={"title": "Lanterna", "prompt": "Mangá"})
    assert cov.status_code == 200
    assert cov.json()["title"] == "Lanterna"

    assert client.post(f"/api/comics/{pub_id}/jobs/cover", json={}).status_code == 200
    assert (
        client.post(f"/api/comics/{pub_id}/jobs/export", json={"what": "book"}).status_code == 200
    )

    page_res = client.post(f"/api/comics/{pub_id}/pages", json={"title": "Página 1"})
    assert page_res.status_code == 200
    page_id = page_res.json()["id"]

    runtime = client.app.state.runtime  # type: ignore[attr-defined]
    store = ComicStore(runtime, LOCAL_WORKSPACE, pub_id)
    book = store.load()
    page = book.page(page_id)
    png = _sample_png()
    p_rev = store.put_png(png, "p1.png", comic_provenance(GeneratorSource.PROCEDURAL))
    store.set_page_art(page, p_rev)
    page.status = "done"
    store.save_page(page)

    c_rev = store.put_png(png, "cover.png", comic_provenance(GeneratorSource.UPLOAD))
    store.set_cover_art(book.cover, c_rev)
    book.cover.status = "done"
    store.save_cover(book.cover)

    book = store.load()
    reading_rev = comics_pipeline.export_comic(store, book, channel="pdf", what="book")
    assert store.read(reading_rev).startswith(b"%PDF-")

    cover_rev = comics_pipeline.export_cover(store, book)
    assert store.read(cover_rev).startswith(b"%PDF-")


def test_prose_unified_export_endpoints_and_pdfs(client: TestClient) -> None:
    pub_id = _create_pub(client, "prose_book", "Caderno de Viagem")

    ch_res = client.post(
        f"/api/prose/{pub_id}/chapters",
        json={"title": "Capítulo 1", "summary": "Início"},
    )
    assert ch_res.status_code == 200
    ch_id = ch_res.json()["id"]
    patch_res = client.patch(
        f"/api/prose/{pub_id}/chapters/{ch_id}",
        json={"body": "Era uma manhã tranquila na estação de trem.\n\nA viagem apenas começava."},
    )
    assert patch_res.status_code == 200

    book_res = client.get(f"/api/prose/{pub_id}")
    assert book_res.status_code == 200
    assert "cover" in book_res.json()
    assert "synopsis" in book_res.json()

    pf = client.get(f"/api/prose/{pub_id}/preflight")
    assert pf.status_code == 200
    _assert_preflight_contract(pf.json())
    assert pf.json()["physical_pages"] >= 3

    geo = client.get(f"/api/prose/{pub_id}/cover-geometry")
    assert geo.status_code == 200
    _assert_geometry_contract(geo.json())
    assert geo.json()["pages"] >= 3

    cov = client.put(f"/api/prose/{pub_id}/cover", json={"title": "Viagem", "prompt": "Editorial"})
    assert cov.status_code == 200
    assert cov.json()["title"] == "Viagem"

    assert client.post(f"/api/prose/{pub_id}/jobs/cover", json={}).status_code == 200
    assert client.post(f"/api/prose/{pub_id}/jobs/export", json={"what": "book"}).status_code == 200

    runtime = client.app.state.runtime  # type: ignore[attr-defined]
    store = ProseStore(runtime, LOCAL_WORKSPACE, pub_id)
    book = store.load()
    c_rev = store.put_png(_sample_png(), "cover.png", prose_provenance(GeneratorSource.UPLOAD))
    store.set_cover_art(book.cover, c_rev)
    book.cover.status = "done"
    store.save_cover(book.cover)

    book = store.load()
    reading_rev = prose_pipeline.export_prose(store, book, channel="pdf", what="book")
    assert store.read(reading_rev).startswith(b"%PDF-")

    cover_rev = prose_pipeline.export_cover(store, book)
    assert store.read(cover_rev).startswith(b"%PDF-")
