"""Testes de geração de relatório técnico em PDF."""

from backend.app.services.evaluator import normalize_report_payload
from backend.app.services.image_processor import ProcessedImage
from backend.app.services.pdf_generator import generate_report_pdf


def test_generate_report_pdf_returns_valid_pdf_bytes():
    img = ProcessedImage(
        screen_id="tela-1",
        label="Página Inicial & Destaques <Teste>",
        page_type="Página inicial",
        filename="home.png",
        image_format="PNG",
        mime_type="image/png",
        width=1280,
        height=720,
        size_bytes=5000,
        dominant_colors=["#FFFFFF", "#0F2744"],
        base64_data="ZmFrZQ==",
    )
    report = normalize_report_payload(
        raw_ai_data={
            "executive_summary": {"overall_quality_summary": "Resumo com caracteres especiais: A & B < C."},
            "nielsen_heuristics": [],
            "color_psychology": {"overview": "Análise cromática.", "color_problems": []},
            "ergonomics": {
                "physical_ergonomics": {"summary": "Resumo físico.", "limitations": "Sem postura.", "findings": []},
                "cognitive_ergonomics": {"summary": "Resumo cognitivo.", "findings": []},
            },
            "problems": [
                {
                    "id": "PROB-001",
                    "title": "Botão pequeno & pouco visível",
                    "source_screenshot": "Página Inicial & Destaques <Teste>",
                    "visual_region": "Rodapé",
                    "description": "Botão com baixa área de toque.",
                    "theoretical_basis": "WCAG 2.2",
                    "category": "Ergonomia Física",
                    "severity": "Médio",
                    "verification_status": "confirmado visualmente",
                    "ux_impact": "Dificuldade em dispositivos móveis.",
                    "improvement_suggestion": "Ampliar área para ao menos 44x44px.",
                }
            ],
            "general_recommendations": [],
            "conclusion": "Conclusão válida.",
        },
        evaluation_id="pdf001",
        site_name="Site & Teste",
        evaluation_context="",
        images=[img],
        provider_name="gemini",
        model_name="gemini-2.5-flash",
    )

    pdf_bytes = generate_report_pdf(report)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1500
