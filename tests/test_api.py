"""Testes de integração da API FastAPI sem expor segredos nem simular dados no app."""

import io
import json
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.config import Settings
from backend.app.main import create_app


def _make_settings(tmp_path: Path, gemini_key: str = "") -> Settings:
    project_root = Path(__file__).resolve().parents[1]
    return Settings(
        ai_provider="gemini",
        gemini_api_key=gemini_key,
        gemini_model="gemini-2.5-flash",
        openai_api_key="",
        openai_model="gpt-4o",
        anthropic_api_key="",
        anthropic_model="claude-sonnet-4-20250514",
        max_images=5,
        max_image_size_mb=5,
        ai_request_timeout_seconds=30,
        app_host="127.0.0.1",
        app_port=8000,
        frontend_dir=project_root / "frontend",
        data_dir=tmp_path / "data",
    )


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (300, 200), color=(37, 99, 235)).save(buf, format="PNG")
    return buf.getvalue()


def test_health_does_not_leak_api_key(tmp_path: Path):
    secret = "SUPER_SECRET_TEST_KEY_98765"
    app = create_app(_make_settings(tmp_path, gemini_key=secret))
    client = TestClient(app)

    res = client.get("/api/health")
    assert res.status_code == 200
    body_text = res.text
    assert secret not in body_text
    payload = res.json()
    assert payload["ai"]["configured"] is True
    assert payload["ai"]["provider"] == "gemini"


def test_index_page_serves_html(tmp_path: Path):
    app = create_app(_make_settings(tmp_path))
    client = TestClient(app)

    res = client.get("/")
    assert res.status_code == 200
    assert "Avaliador de Usabilidade Web" in res.text


def test_evaluate_returns_503_when_no_api_key_configured(tmp_path: Path):
    app = create_app(_make_settings(tmp_path, gemini_key=""))
    client = TestClient(app)

    meta = json.dumps([{"screen_id": "s1", "label": "Tela 1", "page_type": "Página inicial"}])
    res = client.post(
        "/api/evaluate",
        files=[("files", ("home.png", _png_bytes(), "image/png"))],
        data={"screens_metadata": meta, "site_name": "Meu Site"},
    )
    assert res.status_code == 503
    assert "GEMINI_API_KEY" in res.json()["detail"]


def test_evaluate_end_to_end_with_stub_provider_and_pdf_download(tmp_path: Path, monkeypatch):
    app = create_app(_make_settings(tmp_path, gemini_key="configured-in-test"))
    client = TestClient(app)

    class StubProvider:
        provider_name = "gemini"
        model_name = "gemini-2.5-flash"

        async def analyze_screenshots(self, *, system_prompt, user_prompt, images, timeout_seconds):
            assert len(images) == 1
            return {
                "executive_summary": {
                    "overall_quality_summary": "Boa estrutura geral observada.",
                    "positive_aspects": ["Navegação superior clara."],
                    "main_problems_summary": ["Ausência de rótulo visível em campo de busca."],
                },
                "nielsen_heuristics": [
                    {
                        "number": 6,
                        "name": "Reconhecimento em vez de memorização",
                        "evidences": ["Ícone de lupa sem texto auxiliar."],
                        "problems_identified": ["Usuário precisa inferir finalidade do campo."],
                        "severity": "Médio",
                        "improvement_suggestion": "Adicionar placeholder ou rótulo descritivo.",
                        "status": "problema identificado",
                    }
                ],
                "color_psychology": {
                    "overview": "Paleta azul transmite sobriedade.",
                    "palette_and_identity_consistency": "Consistente.",
                    "contrast_and_accessibility_summary": "Contraste adequado nos botões principais.",
                    "color_problems": [],
                },
                "ergonomics": {
                    "physical_ergonomics": {
                        "summary": "Áreas clicáveis visíveis.",
                        "limitations": "Postura e esforço físico não avaliáveis por captura.",
                        "findings": [],
                    },
                    "cognitive_ergonomics": {
                        "summary": "Fluxo compreensível.",
                        "findings": [],
                    },
                },
                "problems": [
                    {
                        "id": "PROB-001",
                        "title": "Campo de busca sem rótulo explícito",
                        "source_screenshot": "Tela 1",
                        "visual_region": "Cabeçalho direito",
                        "description": "Apenas ícone de lupa sem texto indicativo.",
                        "theoretical_basis": "Heurística 6 de Nielsen",
                        "category": "Heurísticas de Nielsen",
                        "severity": "Médio",
                        "verification_status": "confirmado visualmente",
                        "ux_impact": "Pode gerar hesitação em usuários iniciantes.",
                        "improvement_suggestion": "Exibir rótulo 'Buscar' visível.",
                    }
                ],
                "general_recommendations": [
                    {
                        "severity": "Médio",
                        "title": "Explicitar rótulo da busca",
                        "action": "Adicionar texto auxiliar ao campo.",
                        "expected_benefit": "Melhora reconhecimento imediato.",
                        "related_problem_ids": ["PROB-001"],
                    }
                ],
                "conclusion": "Interface com boa base estrutural e oportunidade pontual de clareza.",
            }

    monkeypatch.setattr(
        "backend.app.services.evaluator.build_ai_provider",
        lambda settings: StubProvider(),
    )

    meta = json.dumps([{"screen_id": "s1", "label": "Tela 1", "page_type": "Página inicial"}])
    res = client.post(
        "/api/evaluate",
        files=[("files", ("home.png", _png_bytes(), "image/png"))],
        data={"screens_metadata": meta, "site_name": "Site Acadêmico"},
    )
    assert res.status_code == 200
    report = res.json()
    assert report["identification"]["site_name"] == "Site Acadêmico"
    assert len(report["nielsen_heuristics"]) == 10
    assert report["statistics"]["total_problems"] == 1

    eval_id = report["evaluation_id"]
    get_res = client.get(f"/api/evaluations/{eval_id}")
    assert get_res.status_code == 200

    pdf_res = client.get(f"/api/evaluations/{eval_id}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")


def test_evaluate_rejects_invalid_image_format_and_unknown_report(tmp_path: Path):
    app = create_app(_make_settings(tmp_path, gemini_key="configured-in-test"))
    client = TestClient(app)

    meta = json.dumps([{"screen_id": "s1", "label": "Tela 1", "page_type": "Página inicial"}])
    res = client.post(
        "/api/evaluate",
        files=[("files", ("doc.txt", b"hello", "text/plain"))],
        data={"screens_metadata": meta},
    )
    assert res.status_code == 400

    not_found = client.get("/api/evaluations/naoexiste123/pdf")
    assert not_found.status_code == 404
