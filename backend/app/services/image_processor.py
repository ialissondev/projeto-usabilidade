"""Validação, extração de metadados reais e preparação de imagens para análise multimodal."""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
ALLOWED_PIL_FORMATS = {"PNG", "JPEG"}
ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/jpg"}


class ImageValidationError(ValueError):
    """Erro levantado quando uma captura de tela falha na validação."""


@dataclass
class ProcessedImage:
    """Representação validada de uma captura de tela pronta para envio à IA."""

    screen_id: str
    label: str
    page_type: str
    filename: str
    image_format: str
    mime_type: str
    width: int
    height: int
    size_bytes: int
    dominant_colors: list[str]
    base64_data: str


def _extract_dominant_colors(image: Image.Image, max_colors: int = 5) -> list[str]:
    """Extrai as cores predominantes reais da imagem em formato hexadecimal."""
    rgb_image = image.convert("RGB")
    thumb = rgb_image.copy()
    thumb.thumbnail((160, 160))
    quantized = thumb.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette() or []
    counts = quantized.getcolors() or []
    counts.sort(key=lambda item: item[0], reverse=True)

    hex_colors: list[str] = []
    for _, color_index in counts[:max_colors]:
        offset = color_index * 3
        if offset + 2 < len(palette):
            r, g, b = palette[offset], palette[offset + 1], palette[offset + 2]
            hex_code = f"#{r:02X}{g:02X}{b:02X}"
            if hex_code not in hex_colors:
                hex_colors.append(hex_code)
    return hex_colors


def _encode_for_ai(image: Image.Image, original_format: str, raw_bytes: bytes) -> tuple[str, str]:
    """Prepara os bytes da imagem para o modelo multimodal mantendo alta nitidez."""
    max_dimension = 2400
    needs_resize = max(image.width, image.height) > max_dimension
    if not needs_resize and len(raw_bytes) <= 4 * 1024 * 1024:
        mime_type = "image/png" if original_format == "PNG" else "image/jpeg"
        return base64.b64encode(raw_bytes).decode("ascii"), mime_type

    working = ImageOps.exif_transpose(image)
    if needs_resize:
        working.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    if original_format == "PNG":
        working.save(buffer, format="PNG", optimize=True)
        mime_type = "image/png"
    else:
        if working.mode not in ("RGB", "L"):
            working = working.convert("RGB")
        working.save(buffer, format="JPEG", quality=90, optimize=True)
        mime_type = "image/jpeg"

    return base64.b64encode(buffer.getvalue()).decode("ascii"), mime_type


def process_screenshot(
    *,
    raw_bytes: bytes,
    filename: str,
    content_type: str | None,
    screen_id: str,
    label: str,
    page_type: str,
    max_size_bytes: int,
) -> ProcessedImage:
    """Valida formato, tamanho e integridade da imagem e extrai seus metadados reais."""
    safe_filename = (filename or "captura").strip()
    lower_name = safe_filename.lower()

    if not any(lower_name.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise ImageValidationError(
            f"O arquivo '{safe_filename}' possui formato não suportado. Envie apenas PNG, JPG ou JPEG."
        )

    if content_type and content_type.lower() not in ALLOWED_MIME_TYPES and content_type != "application/octet-stream":
        raise ImageValidationError(
            f"O tipo MIME '{content_type}' do arquivo '{safe_filename}' não é permitido. Utilize PNG, JPG ou JPEG."
        )

    if not raw_bytes:
        raise ImageValidationError(f"O arquivo '{safe_filename}' está vazio.")

    if len(raw_bytes) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        raise ImageValidationError(
            f"O arquivo '{safe_filename}' excede o limite máximo de {max_mb:.0f} MB."
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()

        with Image.open(io.BytesIO(raw_bytes)) as img:
            detected_format = (img.format or "").upper()
            if detected_format not in ALLOWED_PIL_FORMATS:
                raise ImageValidationError(
                    f"O conteúdo real de '{safe_filename}' não corresponde a uma imagem PNG ou JPEG válida."
                )
            transposed = ImageOps.exif_transpose(img)
            width, height = transposed.size
            if width < 50 or height < 50:
                raise ImageValidationError(
                    f"A imagem '{safe_filename}' ({width}x{height}px) é pequena demais para uma análise visual confiável."
                )
            dominant_colors = _extract_dominant_colors(transposed)
            b64_payload, mime_type = _encode_for_ai(transposed, detected_format, raw_bytes)
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            f"Não foi possível processar a imagem '{safe_filename}': arquivo corrompido ou inválido."
        ) from exc

    return ProcessedImage(
        screen_id=screen_id,
        label=label,
        page_type=page_type,
        filename=safe_filename,
        image_format=detected_format,
        mime_type=mime_type,
        width=width,
        height=height,
        size_bytes=len(raw_bytes),
        dominant_colors=dominant_colors,
        base64_data=b64_payload,
    )
