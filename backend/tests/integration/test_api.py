from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_workspace_is_local(client: TestClient) -> None:
    assert client.get("/api/workspace").json()["id"] == "local"


def test_list_kinds(client: TestClient) -> None:
    keys = {k["key"] for k in client.get("/api/kinds").json()}
    assert {"coloring_book", "word_search", "crossword"} <= keys


def test_unknown_kind_is_404(client: TestClient) -> None:
    res = client.get("/api/kinds/nope/schemas")
    assert res.status_code == 404
    assert res.json()["error"] == "not_found"


def test_briefing_schema_has_ptbr_labels(client: TestClient) -> None:
    schema = client.get("/api/kinds/coloring_book/schemas").json()["briefing"]
    assert schema["properties"]["theme"]["title"] == "Ideia central"
    assert schema["properties"]["theme"]["x-ui-widget"] == "textarea"
