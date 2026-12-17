"""Testes de normalização do relatório acadêmico de usabilidade."""

from backend.app.models.schemas import ACADEMIC_REFERENCES
from backend.app.services.evaluator import normalize_report_payload
from backend.app.services.image_processor import ProcessedImage


def _sample_processed_image() -> ProcessedImage:
    return ProcessedImage(
        screen_id="tela-1",
        label="Tela Principal",
        page_type="Página inicial",
        filename="home.png",
        image_format="PNG",
        mime_type="image/png",
        width=1280,
        height=720,
        size_bytes=12345,
        dominant_colors=["#FFFFFF", "#1E3A5F"],
        base64_data="ZmFrZQ==",
    )


def test_normalize_report_fills_all_10_heuristics_and_sorts_severity():
    raw_ai_output = {
        "executive_summary": {
            "overall_quality_summary": "Interface funcional com pontos de melhoria em contraste.",
            "positive_aspects": ["Menu superior visível na Tela Principal."],
            "main_problems_summary": ["Baixo contraste em texto secundário."],
        },
        "nielsen_heuristics": [
            {
                "number": 1,
                "name": "Visibilidade do status do sistema",
                "evidences": ["Não há indicador de carregamento estático visível."],
                "problems_identified": [],
                "severity": "Não aplicável",
                "improvement_suggestion": "Testar comportamento dinâmico em envio de formulários.",
                "status": "não foi possível avaliar",
                "limitation_note": "Estados de feedback dependem de interação real.",
            },
            {
                "number": 8,
                "name": "Estética e design minimalista",
                "evidences": ["Excesso de banners concorrendo com o CTA principal."],
                "problems_identified": ["Poluição visual acima da dobra."],
                "severity": "Alto",
                "improvement_suggestion": "Reduzir banners promocionais simultâneos.",
                "status": "problema identificado",
            },
        ],
        "color_psychology": {
            "overview": "Paleta predominante em azul e branco.",
            "palette_and_identity_consistency": "Coerente na tela analisada.",
            "contrast_and_accessibility_summary": "Texto cinza claro sobre fundo branco merece aferição WCAG 2.2.",
            "color_problems": [
                {
                    "element_analyzed": "Subtítulo da seção hero",
                    "screenshot_ref": "Tela Principal",
                    "colors_identified": ["#94A3B8", "#FFFFFF"],
                    "visual_problem": "Baixo contraste aparente entre texto e fundo.",
                    "ux_impact": "Dificulta leitura para usuários com baixa visão.",
                    "color_psychology_basis": "Tons muito suaves reduzem percepção de hierarquia.",
                    "accessibility_note": "Validar razão mínima de 4.5:1 (WCAG 2.2).",
                    "severity": "Alto",
                    "improvement_suggestion": "Escurecer a cor do texto para #475569 ou superior.",
                }
            ],
        },
        "ergonomics": {
            "physical_ergonomics": {
                "summary": "Botões principais possuem dimensão adequada.",
                "limitations": "Postura corporal e esforço muscular não podem ser avaliados por screenshots.",
                "findings": [],
            },
            "cognitive_ergonomics": {
                "summary": "Hierarquia visual parcialmente comprometida por múltiplos banners.",
                "findings": [
                    {
                        "element_analyzed": "Área superior de destaques",
                        "screenshot_ref": "Tela Principal",
                        "problem_identified": "Competição visual entre três chamadas simultâneas.",
                        "cognitive_consequence": "Aumenta o tempo de busca visual e a carga cognitiva.",
                        "theoretical_basis": "ISO 9241-210:2019 e Nielsen (1993).",
                        "severity": "Médio",
                        "improvement_suggestion": "Definir apenas uma ação primária de destaque.",
                    }
                ],
            },
        },
        "problems": [
            {
                "id": "PROB-002",
                "title": "Competição visual no topo",
                "source_screenshot": "Tela Principal",
                "visual_region": "Seção superior (hero)",
                "description": "Múltiplos banners concorrem pela atenção.",
                "theoretical_basis": "Heurística 8 de Nielsen",
                "category": "Ergonomia Cognitiva",
                "severity": "Baixo",
                "verification_status": "confirmado visualmente",
                "ux_impact": "Aumenta esforço de varredura.",
                "improvement_suggestion": "Simplificar a área superior.",
            },
            {
                "id": "PROB-001",
                "title": "Contraste insuficiente em subtítulo",
                "source_screenshot": "Tela Principal",
                "visual_region": "Cabeçalho do bloco principal",
                "description": "Texto claro sobre fundo branco.",
                "theoretical_basis": "W3C WCAG 2.2",
                "category": "Psicologia das Cores",
                "severity": "Crítico",
                "verification_status": "confirmado visualmente",
                "ux_impact": "Pode impedir leitura do conteúdo.",
                "improvement_suggestion": "Aumentar contraste do texto.",
            },
        ],
        "general_recommendations": [
            {
                "severity": "Baixo",
                "title": "Ajustar espaçamento",
                "action": "Padronizar margens.",
                "expected_benefit": "Leitura mais confortável.",
                "related_problem_ids": ["PROB-002"],
            },
            {
                "severity": "Crítico",
                "title": "Corrigir contraste",
                "action": "Aplicar razão mínima 4.5:1.",
                "expected_benefit": "Conformidade com WCAG 2.2.",
                "related_problem_ids": ["PROB-001"],
            },
        ],
        "conclusion": "Conclusão acadêmica de teste.",
    }

    report = normalize_report_payload(
        raw_ai_data=raw_ai_output,
        evaluation_id="eval123",
        site_name="Portal Teste",
        evaluation_context="Contexto acadêmico",
        images=[_sample_processed_image()],
        provider_name="gemini",
        model_name="gemini-2.5-flash",
    )

    assert len(report.nielsen_heuristics) == 10
    assert [h.number for h in report.nielsen_heuristics] == list(range(1, 11))
    assert report.nielsen_heuristics[0].status == "não foi possível avaliar"
    assert report.nielsen_heuristics[7].status == "problema identificado"
    assert report.problems[0].severity == "Crítico"
    assert report.problems[1].severity == "Baixo"
    assert report.general_recommendations[0].priority_order == 1
    assert report.general_recommendations[0].severity == "Crítico"
    assert report.statistics is not None
    assert report.statistics.total_problems == 2
    assert report.statistics.severity_counts["Crítico"] == 1
    assert report.academic_references == ACADEMIC_REFERENCES
