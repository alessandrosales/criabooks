from typing import Any

from fastapi.testclient import TestClient


def test_create_publication_starts_with_body_section(
    client: TestClient, word_search: dict[str, Any]
) -> None:
    assert word_search["kind"] == "word_search"
    assert word_search["status"] == "draft"
    assert word_search["current_stage"] == "briefing"
    assert word_search["briefing"] is None
    assert word_search["settings"]["grid_size"] == 15  # defaults from the Kind
    [section] = word_search["sections"]
    assert section["role"] == "body"
    assert section["kind"] == "word_search"


def test_list_publications_with_page_count(client: TestClient, word_search: dict[str, Any]) -> None:
    section_id = word_search["sections"][0]["id"]
    client.post(f"/api/sections/{section_id}/pages", json={})
    [summary] = client.get("/api/publications").json()
    assert summary["id"] == word_search["id"]
    assert summary["page_count"] == 1


def test_create_with_unknown_kind_is_404(client: TestClient) -> None:
    res = client.post("/api/publications", json={"kind": "nope", "title": "X"})
    assert res.status_code == 404


def test_create_rejects_bad_language(client: TestClient) -> None:
    res = client.post(
        "/api/publications", json={"kind": "word_search", "title": "X", "language": "português"}
    )
    assert res.status_code == 422


def test_invalid_briefing_returns_issues(client: TestClient, word_search: dict[str, Any]) -> None:
    res = client.put(
        f"/api/publications/{word_search['id']}/briefing",
        json={"data": {"themes": [], "puzzle_count": 0}},
    )
    assert res.status_code == 422
    body = res.json()
    assert body["error"] == "invalid_input"
    paths = {tuple(i["path"]) for i in body["issues"]}
    assert ("themes",) in paths
    assert ("puzzle_count",) in paths


def test_kind_rule_runs_after_schema(client: TestClient, word_search: dict[str, Any]) -> None:
    res = client.put(
        f"/api/publications/{word_search['id']}/briefing", json={"data": {"themes": ["  "]}}
    )
    assert res.status_code == 422
    assert res.json()["issues"][0]["code"] == "empty_theme"


def test_valid_briefing_is_normalized(client: TestClient, word_search: dict[str, Any]) -> None:
    res = client.put(
        f"/api/publications/{word_search['id']}/briefing", json={"data": {"themes": ["frutas"]}}
    )
    assert res.status_code == 200
    assert res.json()["briefing"] == {
        "themes": ["frutas"],
        "audience": "adultos",
        "puzzle_count": 50,
        "difficulty": "medium",
    }


def test_settings_are_validated(client: TestClient, word_search: dict[str, Any]) -> None:
    url = f"/api/publications/{word_search['id']}/settings"
    assert client.put(url, json={"data": {"grid_size": 99}}).status_code == 422
    ok = client.put(url, json={"data": {"grid_size": 20, "seed": 7}})
    assert ok.json()["settings"]["grid_size"] == 20
    assert ok.json()["settings"]["seed"] == 7


def test_stage_must_belong_to_kind(client: TestClient, word_search: dict[str, Any]) -> None:
    url = f"/api/publications/{word_search['id']}/stage"
    # Every Kind follows briefing → guide → pages → export; the outline lives in the guide.
    assert client.put(url, json={"stage": "outline"}).status_code == 422
    assert client.put(url, json={"stage": "pages"}).json()["current_stage"] == "pages"


def test_patch_publication(client: TestClient, word_search: dict[str, Any]) -> None:
    res = client.patch(
        f"/api/publications/{word_search['id']}", json={"title": "Frutas 2", "status": "ready"}
    )
    assert res.json()["title"] == "Frutas 2"
    assert res.json()["status"] == "ready"


def test_structure_crud(client: TestClient, word_search: dict[str, Any]) -> None:
    pub_id = word_search["id"]
    section = client.post(
        f"/api/publications/{pub_id}/sections", json={"role": "answer_key", "title": "Gabarito"}
    ).json()
    assert section["position"] == 1
    page = client.post(f"/api/sections/{section['id']}/pages", json={"template": "grid"}).json()
    block = client.post(
        f"/api/pages/{page['id']}/blocks", json={"type": "answer_grid", "data": {"n": 1}}
    ).json()
    assert block["type"] == "answer_grid"
    updated = client.patch(f"/api/blocks/{block['id']}", json={"data": {"n": 2}}).json()
    assert updated["data"] == {"n": 2}

    tree = client.get(f"/api/publications/{pub_id}").json()
    [_, key] = tree["sections"]
    assert key["pages"][0]["blocks"][0]["id"] == block["id"]

    assert client.delete(f"/api/pages/{page['id']}").status_code == 204
    assert client.patch(f"/api/blocks/{block['id']}", json={"data": {}}).status_code == 404
    assert client.delete(f"/api/sections/{section['id']}").status_code == 204


def test_section_kind_must_exist(client: TestClient, word_search: dict[str, Any]) -> None:
    res = client.post(
        f"/api/publications/{word_search['id']}/sections",
        json={"title": "X", "kind": "nope"},
    )
    assert res.status_code == 404


def test_mixed_section_kind(client: TestClient, word_search: dict[str, Any]) -> None:
    res = client.post(
        f"/api/publications/{word_search['id']}/sections",
        json={"title": "Para colorir", "kind": "coloring_book"},
    )
    assert res.json()["kind"] == "coloring_book"


def test_invalid_block_type(client: TestClient, word_search: dict[str, Any]) -> None:
    section_id = word_search["sections"][0]["id"]
    page = client.post(f"/api/sections/{section_id}/pages", json={}).json()
    res = client.post(f"/api/pages/{page['id']}/blocks", json={"type": "Bad Type!"})
    assert res.status_code == 422


def test_delete_publication_removes_everything(
    client: TestClient, word_search: dict[str, Any]
) -> None:
    pub_id = word_search["id"]
    page = client.post(f"/api/sections/{word_search['sections'][0]['id']}/pages", json={}).json()
    assert client.delete(f"/api/publications/{pub_id}").status_code == 204
    assert client.get(f"/api/publications/{pub_id}").status_code == 404
    assert client.delete(f"/api/pages/{page['id']}").status_code == 404
    assert client.get("/api/publications").json() == []
