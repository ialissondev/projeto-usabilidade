"""Ponto de entrada para iniciar o servidor web localmente."""

import uvicorn

from backend.app.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "backend.app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=False,
    )
