"""FastAPI application factory and API entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from book_studio.assets.api.router import router as assets_router
from book_studio.bootstrap import build_runtime
from book_studio.config import Settings, get_settings
from book_studio.generation.api.providers_router import router as providers_router
from book_studio.generation.api.router import router as jobs_router
from book_studio.kinds.api.router import router as kinds_router
from book_studio.publishing.api.router import router as publishing_router
from book_studio.studio.ai_api import router as ai_router
from book_studio.studio.briefing import router as briefing_suggest_router
from book_studio.studio.briefing import title_router as title_suggest_router
from book_studio.studio.coloring.api import catalog as coloring_catalog
from book_studio.studio.coloring.api import router as coloring_router
from book_studio.studio.comics.api import catalog as comics_catalog
from book_studio.studio.comics.api import router as comics_router
from book_studio.studio.prose.api import router as prose_router
from book_studio.studio.puzzles.api import router as puzzles_router
from book_studio.studio.settings_suggest import router as settings_suggest_router
from book_studio.web.errors import install_error_handlers
from book_studio.workspace.api.router import router as workspace_router


def create_app(settings: Settings | None = None) -> FastAPI:
    runtime = build_runtime(settings)
    app = FastAPI(title="Criabooks API", version="2.0.0a0")
    app.state.runtime = runtime
    app.add_middleware(
        CORSMiddleware,
        allow_origins=runtime.settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )
    install_error_handlers(app)

    @app.get("/health", tags=["system"], operation_id="health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    for router in (
        workspace_router,
        kinds_router,
        publishing_router,
        assets_router,
        jobs_router,
        providers_router,
        ai_router,
        briefing_suggest_router,
        title_suggest_router,
        settings_suggest_router,
        coloring_catalog,
        coloring_router,
        comics_catalog,
        comics_router,
        prose_router,
        puzzles_router,
    ):
        app.include_router(router, prefix="/api")
    return app


def run() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "book_studio.main:create_app",
        factory=True,
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
