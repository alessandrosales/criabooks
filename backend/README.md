# Book Studio — backend

FastAPI + Python 3.12 (uv). Monólito modular: cada contexto em `src/book_studio/<contexto>/`
com as camadas `domain/ application/ infrastructure/ api/`. Veja `../docs/arquitetura/`.

```bash
uv sync
uv run book-studio-api      # http://127.0.0.1:8001/docs
uv run book-studio-worker
uv run pytest && uv run ruff check . && uv run mypy
```
