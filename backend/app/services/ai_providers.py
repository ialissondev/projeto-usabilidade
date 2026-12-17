"""Camada de integração com provedores de IA multimodal (Gemini, OpenAI, Anthropic)."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any

import httpx

from backend.app.config import Settings
from backend.app.services.image_processor import ProcessedImage


class AIProviderError(RuntimeError):
    """Erro explícito de configuração, comunicação ou resposta do provedor de IA."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extrai e valida o JSON retornado pelo modelo multimodal."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    raise AIProviderError(
        "O modelo multimodal retornou uma resposta fora do formato JSON esperado. Tente novamente.",
        status_code=502,
    )


class MultimodalAIProvider(ABC):
    """Interface base para provedores de IA com visão computacional."""

    provider_name: str
    model_name: str

    @abstractmethod
    async def analyze_screenshots(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        images: list[ProcessedImage],
        timeout_seconds: int,
    ) -> dict[str, Any]:
        """Envia instruções e imagens ao provedor e retorna o JSON estruturado."""


class GeminiProvider(MultimodalAIProvider):
    """Integração direta com a API multimodal do Google Gemini."""

    def __init__(self, api_key: str, model_name: str) -> None:
        self.provider_name = "gemini"
        self.api_key = api_key
        self.model_name = model_name

    async def analyze_screenshots(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        images: list[ProcessedImage],
        timeout_seconds: int,
    ) -> dict[str, Any]:
        parts: list[dict[str, Any]] = [{"text": user_prompt}]
        for idx, img in enumerate(images, start=1):
            parts.append(
                {
                    "text": (
                        f"\n[Captura {idx}] ID: {img.screen_id} | Rótulo: {img.label} | "
                        f"Tipo de página: {img.page_type} | Arquivo: {img.filename} | "
                        f"Dimensões: {img.width}x{img.height}px | "
                        f"Cores dominantes detectadas: {', '.join(img.dominant_colors)}"
                    )
                }
            )
            parts.append(
                {
                    "inline_data": {
                        "mime_type": img.mime_type,
                        "data": img.base64_data,
                    }
                }
            )

        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent"
        )
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

        data = await _post_json(url=url, headers=headers, payload=payload, timeout_seconds=timeout_seconds, provider="Google Gemini")
        candidates = data.get("candidates") or []
        if not candidates:
            block_reason = (data.get("promptFeedback") or {}).get("blockReason", "")
            raise AIProviderError(
                f"O Google Gemini não retornou análise para as imagens enviadas. {block_reason}".strip(),
                status_code=502,
            )

        content_parts = (candidates[0].get("content") or {}).get("parts") or []
        text_chunks = [part.get("text", "") for part in content_parts if part.get("text")]
        if not text_chunks:
            raise AIProviderError("Resposta vazia recebida do Google Gemini.", status_code=502)

        return _extract_json_object("\n".join(text_chunks))


class OpenAIProvider(MultimodalAIProvider):
    """Integração multimodal com OpenAI Chat Completions (Vision)."""

    def __init__(self, api_key: str, model_name: str) -> None:
        self.provider_name = "openai"
        self.api_key = api_key
        self.model_name = model_name

    async def analyze_screenshots(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        images: list[ProcessedImage],
        timeout_seconds: int,
    ) -> dict[str, Any]:
        user_content: list[dict[str, Any]] = [{"type": "text", "text": user_prompt}]
        for idx, img in enumerate(images, start=1):
            user_content.append(
                {
                    "type": "text",
                    "text": (
                        f"\n[Captura {idx}] ID: {img.screen_id} | Rótulo: {img.label} | "
                        f"Tipo de página: {img.page_type} | Arquivo: {img.filename} | "
                        f"Dimensões: {img.width}x{img.height}px | "
                        f"Cores dominantes detectadas: {', '.join(img.dominant_colors)}"
                    ),
                }
            )
            user_content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{img.mime_type};base64,{img.base64_data}",
                        "detail": "high",
                    },
                }
            )

        payload = {
            "model": self.model_name,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        data = await _post_json(
            url="https://api.openai.com/v1/chat/completions",
            headers=headers,
            payload=payload,
            timeout_seconds=timeout_seconds,
            provider="OpenAI",
        )
        choices = data.get("choices") or []
        if not choices:
            raise AIProviderError("A OpenAI não retornou conteúdo na resposta.", status_code=502)

        text = ((choices[0].get("message") or {}).get("content") or "").strip()
        if not text:
            raise AIProviderError("Resposta vazia recebida da OpenAI.", status_code=502)

        return _extract_json_object(text)


class AnthropicProvider(MultimodalAIProvider):
    """Integração multimodal com Anthropic Claude Messages API."""

    def __init__(self, api_key: str, model_name: str) -> None:
        self.provider_name = "anthropic"
        self.api_key = api_key
        self.model_name = model_name

    async def analyze_screenshots(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        images: list[ProcessedImage],
        timeout_seconds: int,
    ) -> dict[str, Any]:
        user_content: list[dict[str, Any]] = [{"type": "text", "text": user_prompt}]
        for idx, img in enumerate(images, start=1):
            user_content.append(
                {
                    "type": "text",
                    "text": (
                        f"\n[Captura {idx}] ID: {img.screen_id} | Rótulo: {img.label} | "
                        f"Tipo de página: {img.page_type} | Arquivo: {img.filename} | "
                        f"Dimensões: {img.width}x{img.height}px | "
                        f"Cores dominantes detectadas: {', '.join(img.dominant_colors)}"
                    ),
                }
            )
            user_content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": img.mime_type,
                        "data": img.base64_data,
                    },
                }
            )

        payload = {
            "model": self.model_name,
            "max_tokens": 8192,
            "temperature": 0.2,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_content}],
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        data = await _post_json(
            url="https://api.anthropic.com/v1/messages",
            headers=headers,
            payload=payload,
            timeout_seconds=timeout_seconds,
            provider="Anthropic",
        )
        content_blocks = data.get("content") or []
        text_chunks = [block.get("text", "") for block in content_blocks if block.get("type") == "text"]
        if not text_chunks:
            raise AIProviderError("Resposta vazia recebida da Anthropic.", status_code=502)

        return _extract_json_object("\n".join(text_chunks))


async def _post_json(
    *,
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout_seconds: int,
    provider: str,
) -> dict[str, Any]:
    """Executa chamada HTTP POST com tratamento robusto de falhas e sem expor credenciais."""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_seconds)) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        raise AIProviderError(
            f"Tempo limite excedido ao aguardar resposta do provedor {provider} ({timeout_seconds}s).",
            status_code=504,
        ) from exc
    except httpx.RequestError as exc:
        raise AIProviderError(
            f"Falha de comunicação com a API do provedor {provider}: verifique a conectividade de rede do servidor.",
            status_code=502,
        ) from exc

    if response.status_code in (401, 403):
        raise AIProviderError(
            f"Falha de autenticação no provedor {provider}: verifique a chave de API configurada no backend (.env).",
            status_code=503,
        )
    if response.status_code == 429:
        raise AIProviderError(
            f"Limite de requisições ou cota excedida no provedor {provider}. Aguarde e tente novamente.",
            status_code=429,
        )
    if response.status_code >= 400:
        detail = ""
        try:
            err_json = response.json()
            detail = (
                (err_json.get("error") or {}).get("message")
                if isinstance(err_json.get("error"), dict)
                else str(err_json.get("error") or "")
            )
        except Exception:
            detail = response.text[:240]
        raise AIProviderError(
            f"Erro retornado pelo provedor {provider} (HTTP {response.status_code}): {detail}".strip(),
            status_code=502,
        )

    try:
        return response.json()
    except ValueError as exc:
        raise AIProviderError(
            f"Resposta inválida (não JSON) recebida do provedor {provider}.",
            status_code=502,
        ) from exc


def build_ai_provider(settings: Settings) -> MultimodalAIProvider:
    """Instancia o provedor multimodal configurado nas variáveis de ambiente."""
    provider = settings.ai_provider.lower().strip()
    if provider == "gemini":
        if not settings.gemini_api_key:
            raise AIProviderError(
                "Chave GEMINI_API_KEY não configurada no backend. Configure o arquivo .env para executar a análise visual.",
                status_code=503,
            )
        return GeminiProvider(api_key=settings.gemini_api_key, model_name=settings.gemini_model)

    if provider == "openai":
        if not settings.openai_api_key:
            raise AIProviderError(
                "Chave OPENAI_API_KEY não configurada no backend. Configure o arquivo .env para executar a análise visual.",
                status_code=503,
            )
        return OpenAIProvider(api_key=settings.openai_api_key, model_name=settings.openai_model)

    if provider == "anthropic":
        if not settings.anthropic_api_key:
            raise AIProviderError(
                "Chave ANTHROPIC_API_KEY não configurada no backend. Configure o arquivo .env para executar a análise visual.",
                status_code=503,
            )
        return AnthropicProvider(api_key=settings.anthropic_api_key, model_name=settings.anthropic_model)

    raise AIProviderError(
        f"Provedor de IA '{settings.ai_provider}' inválido. Utilize 'gemini', 'openai' ou 'anthropic'.",
        status_code=500,
    )
