"""Configurações de ambiente do backend e validação de provedores de IA."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=False)

AIProviderName = Literal["gemini", "openai", "anthropic"]


@dataclass(frozen=True)
class Settings:
    """Configurações carregadas exclusivamente a partir de variáveis de ambiente."""

    ai_provider: str
    gemini_api_key: str
    gemini_model: str
    openai_api_key: str
    openai_model: str
    anthropic_api_key: str
    anthropic_model: str
    max_images: int
    max_image_size_mb: int
    ai_request_timeout_seconds: int
    app_host: str
    app_port: int
    frontend_dir: Path
    data_dir: Path

    @property
    def max_image_size_bytes(self) -> int:
        return self.max_image_size_mb * 1024 * 1024

    def active_provider_key(self) -> str:
        provider = self.ai_provider.lower().strip()
        if provider == "gemini":
            return self.gemini_api_key
        if provider == "openai":
            return self.openai_api_key
        if provider == "anthropic":
            return self.anthropic_api_key
        return ""

    def active_model_name(self) -> str:
        provider = self.ai_provider.lower().strip()
        if provider == "gemini":
            return self.gemini_model
        if provider == "openai":
            return self.openai_model
        if provider == "anthropic":
            return self.anthropic_model
        return ""

    def is_provider_configured(self) -> bool:
        return bool(self.active_provider_key().strip())

    def public_status(self) -> dict[str, object]:
        """Retorna status público sem expor nenhuma chave de API."""
        provider = self.ai_provider.lower().strip()
        return {
            "provider": provider,
            "model": self.active_model_name(),
            "configured": self.is_provider_configured(),
            "available_providers": {
                "gemini": bool(self.gemini_api_key.strip()),
                "openai": bool(self.openai_api_key.strip()),
                "anthropic": bool(self.anthropic_api_key.strip()),
            },
            "limits": {
                "max_images": self.max_images,
                "max_image_size_mb": self.max_image_size_mb,
                "accepted_formats": ["PNG", "JPG", "JPEG"],
            },
        }


def get_settings() -> Settings:
    """Lê as variáveis de ambiente atuais e constrói o objeto Settings."""
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    return Settings(
        ai_provider=os.getenv("AI_PROVIDER", "gemini").strip().lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o").strip(),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip(),
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514").strip(),
        max_images=max(1, int(os.getenv("MAX_IMAGES", "10"))),
        max_image_size_mb=max(1, int(os.getenv("MAX_IMAGE_SIZE_MB", "10"))),
        ai_request_timeout_seconds=max(15, int(os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "120"))),
        app_host=os.getenv("APP_HOST", "127.0.0.1").strip(),
        app_port=int(os.getenv("APP_PORT", "8000")),
        frontend_dir=BASE_DIR / "frontend",
        data_dir=BASE_DIR / "data",
    )
