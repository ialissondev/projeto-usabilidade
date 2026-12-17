"""Aplicação principal FastAPI e serviço dos arquivos estáticos do frontend."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes import router as api_router
from backend.app.config import Settings, get_settings
from backend.app.services.storage import ReportStorage


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Fábrica da aplicação FastAPI com separação entre API, processamento e interface."""
    settings = custom_settings or get_settings()

    app = FastAPI(
        title="Sistema Inteligente de Avaliação de Usabilidade de Interfaces Web",
        description=(
            "Ferramenta acadêmica de análise heurística (Nielsen), psicologia das cores "
            "e ergonomia física e cognitiva baseada em visão computacional multimodal."
        ),
        version="1.0.0",
    )

    app.state.settings = settings
    app.state.report_storage = ReportStorage(settings.data_dir)
    app.include_router(api_router)

    frontend_dir = settings.frontend_dir
    if frontend_dir.exists():
        app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

        @app.get("/", include_in_schema=False)
        async def serve_index() -> FileResponse:
            return FileResponse(str(frontend_dir / "index.html"))

    return app


app = create_app()
