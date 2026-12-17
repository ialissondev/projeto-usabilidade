"""Rotas HTTP da API REST do sistema de avaliação de usabilidade."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response

from backend.app.config import get_settings
from backend.app.models.schemas import ACADEMIC_REFERENCES, ScreenMetadataInput, UsabilityReport
from backend.app.services.ai_providers import AIProviderError
from backend.app.services.evaluator import evaluate_usability
from backend.app.services.image_processor import ImageValidationError, ProcessedImage, process_screenshot
from backend.app.services.pdf_generator import generate_report_pdf

router = APIRouter(prefix="/api", tags=["usability-evaluation"])


@router.get("/health")
async def health_check(request: Request) -> dict[str, object]:
    """Retorna o estado do serviço e do provedor de IA sem expor credenciais."""
    settings = getattr(request.app.state, "settings", None) or get_settings()
    return {
        "status": "ok",
        "ai": settings.public_status(),
        "academic_references": ACADEMIC_REFERENCES,
    }


@router.post("/evaluate", response_model=UsabilityReport)
async def create_evaluation(
    request: Request,
    files: list[UploadFile] = File(...),
    screens_metadata: str = Form(...),
    site_name: Optional[str] = Form(default=""),
    evaluation_context: Optional[str] = Form(default=""),
) -> UsabilityReport:
    """Recebe capturas de tela e metadados, executa a análise multimodal e retorna o relatório."""
    settings = getattr(request.app.state, "settings", None) or get_settings()

    if not files:
        raise HTTPException(status_code=400, detail="Envie ao menos uma captura de tela (PNG, JPG ou JPEG).")

    if len(files) > settings.max_images:
        raise HTTPException(
            status_code=400,
            detail=f"Quantidade máxima de {settings.max_images} capturas por avaliação excedida.",
        )

    try:
        raw_meta_list = json.loads(screens_metadata)
        if not isinstance(raw_meta_list, list):
            raise ValueError("Metadados inválidos.")
        parsed_meta = [ScreenMetadataInput.model_validate(item) for item in raw_meta_list]
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Os metadados das telas enviadas estão inválidos. Recarregue e tente novamente.",
        ) from exc

    if len(parsed_meta) != len(files):
        raise HTTPException(
            status_code=400,
            detail="A quantidade de metadados não corresponde à quantidade de imagens enviadas.",
        )

    processed_images: list[ProcessedImage] = []
    for upload, meta in zip(files, parsed_meta):
        raw_bytes = await upload.read()
        try:
            processed = process_screenshot(
                raw_bytes=raw_bytes,
                filename=upload.filename or f"{meta.screen_id}.png",
                content_type=upload.content_type,
                screen_id=meta.screen_id,
                label=meta.label,
                page_type=meta.page_type,
                max_size_bytes=settings.max_image_size_bytes,
            )
        except ImageValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        processed_images.append(processed)

    try:
        report = await evaluate_usability(
            settings=settings,
            images=processed_images,
            site_name=site_name or "",
            evaluation_context=evaluation_context or "",
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    storage = request.app.state.report_storage
    storage.save(report)
    return report


@router.get("/evaluations/{evaluation_id}", response_model=UsabilityReport)
async def get_evaluation(request: Request, evaluation_id: str) -> UsabilityReport:
    """Recupera um relatório salvo pelo seu identificador."""
    report = request.app.state.report_storage.get(evaluation_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Relatório de avaliação não encontrado.")
    return report


@router.get("/evaluations/{evaluation_id}/pdf")
async def download_evaluation_pdf(request: Request, evaluation_id: str) -> Response:
    """Gera e disponibiliza o relatório técnico em formato PDF para download."""
    report = request.app.state.report_storage.get(evaluation_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Relatório de avaliação não encontrado.")

    pdf_bytes = generate_report_pdf(report)
    filename = f"relatorio-usabilidade-{evaluation_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
