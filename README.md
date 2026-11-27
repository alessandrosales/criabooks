# Book Studio (v2)

Editora virtual assistida por IA: livros de colorir, puzzles (caça-palavras, cruzadas),
e — no roadmap — mangá, manhwa/webtoon, HQ, revistas, apostilas, livros de atividades,
recortes, livros-jogo, tutoriais e planners.

Sucessor de `../color-book-studio` (v1). Comece por **[docs/README.md](docs/README.md)**.

```
backend/    Python 3.12 · FastAPI · SQLAlchemy · monólito modular por contexto
frontend/   React Router (SPA) · shadcn/ui · TanStack Query · i18n pt-BR
docs/       produto, formatos, arquitetura, ADRs, análise da v1
```

```bash
make setup   # uv sync + npm install
make dev     # API :8000 + worker + web :5173
make check   # lint + typecheck + testes
```
