"""Testes de validação e processamento de capturas de tela."""

import io
import pytest
from PIL import Image

from backend.app.services.image_processor import ImageValidationError, process_screenshot


def _make_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (320, 240), color=(30, 58, 95)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_process_valid_png_and_jpeg():
    png_bytes = _make_image_bytes("PNG", (400, 300), (20, 90, 180))
    processed_png = process_screenshot(
        raw_bytes=png_bytes,
        filename="home.png",
        content_type="image/png",
        screen_id="tela-1",
        label="Página Inicial",
        page_type="Página inicial",
        max_size_bytes=5 * 1024 * 1024,
    )
    assert processed_png.image_format == "PNG"
    assert processed_png.width == 400
    assert processed_png.height == 300
    assert len(processed_png.dominant_colors) >= 1
    assert processed_png.base64_data

    jpg_bytes = _make_image_bytes("JPEG", (640, 480), (240, 240, 240))
    processed_jpg = process_screenshot(
        raw_bytes=jpg_bytes,
        filename="login.jpg",
        content_type="image/jpeg",
        screen_id="tela-2",
        label="Login",
        page_type="Página de login",
        max_size_bytes=5 * 1024 * 1024,
    )
    assert processed_jpg.image_format == "JPEG"
    assert processed_jpg.mime_type == "image/jpeg"


def test_reject_invalid_extension_and_corrupt_content():
    with pytest.raises(ImageValidationError):
        process_screenshot(
            raw_bytes=b"not-an-image",
            filename="documento.pdf",
            content_type="application/pdf",
            screen_id="t1",
            label="PDF",
            page_type="Outra página",
            max_size_bytes=5 * 1024 * 1024,
        )

    with pytest.raises(ImageValidationError):
        process_screenshot(
            raw_bytes=b"corrupted-bytes",
            filename="falsa.png",
            content_type="image/png",
            screen_id="t2",
            label="Corrompida",
            page_type="Outra página",
            max_size_bytes=5 * 1024 * 1024,
        )


def test_reject_oversized_and_tiny_images():
    png_bytes = _make_image_bytes("PNG", (300, 200))
    with pytest.raises(ImageValidationError):
        process_screenshot(
            raw_bytes=png_bytes,
            filename="grande.png",
            content_type="image/png",
            screen_id="t3",
            label="Grande",
            page_type="Outra página",
            max_size_bytes=100,
        )

    tiny_bytes = _make_image_bytes("PNG", (20, 20))
    with pytest.raises(ImageValidationError):
        process_screenshot(
            raw_bytes=tiny_bytes,
            filename="miniatura.png",
            content_type="image/png",
            screen_id="t4",
            label="Miniatura",
            page_type="Outra página",
            max_size_bytes=5 * 1024 * 1024,
        )
