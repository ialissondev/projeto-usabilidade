"""Motor de avaliação heurística, psicologia das cores e ergonomia em IHM."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from backend.app.config import Settings
from backend.app.models.schemas import (
    ACADEMIC_REFERENCES,
    NIELSEN_HEURISTICS_CATALOG,
    CognitiveErgonomicsItem,
    CognitiveErgonomicsSection,
    ColorProblemItem,
    ColorPsychologyAnalysis,
    ErgonomicsAnalysis,
    EvaluatedScreenInfo,
    EvaluationIdentification,
    EvaluationStatistics,
    ExecutiveSummary,
    HeuristicEvaluationItem,
    HeuristicStatus,
    IdentifiedProblem,
    PhysicalErgonomicsItem,
    PhysicalErgonomicsSection,
    PrioritizedRecommendation,
    ProblemCategory,
    SeverityLevel,
    UsabilityReport,
    VerificationStatus,
)
from backend.app.services.ai_providers import MultimodalAIProvider, build_ai_provider
from backend.app.services.image_processor import ProcessedImage

SEVERITY_RANK: dict[str, int] = {
    "Crítico": 0,
    "Alto": 1,
    "Médio": 2,
    "Baixo": 3,
    "Observação": 4,
    "Não aplicável": 5,
}

VALID_SEVERITIES = set(SEVERITY_RANK.keys())
VALID_HEURISTIC_STATUSES = {"adequado", "problema identificado", "não foi possível avaliar"}
VALID_VERIFICATION_STATUSES = {
    "confirmado visualmente",
    "hipótese / requer teste adicional",
    "inconclusivo",
}
VALID_CATEGORIES = {
    "Heurísticas de Nielsen",
    "Psicologia das Cores",
    "Ergonomia Física",
    "Ergonomia Cognitiva",
}


SYSTEM_PROMPT = """Você é um especialista sênior e pesquisador acadêmico em Interação Homem-Máquina (IHM), Ergonomia e Experiência do Usuário (UX).
Sua tarefa é conduzir uma avaliação técnica rigorosa de interfaces web exclusivamente a partir das capturas de tela (screenshots) fornecidas pelo usuário.

REGRAS FUNDAMENTAIS DE RIGOR CIENTÍFICO (OBRIGATÓRIAS):
1. NÃO INVENTE PROBLEMAS, elementos, textos, coordenadas ou dados sobre o site analisado. Toda identificação deve estar fundamentada em evidências visíveis nas capturas de tela enviadas.
2. NÃO CONFUNDA preferências estéticas pessoais com problemas reais de usabilidade. Todo problema precisa de justificativa teórica clara.
3. QUANDO NÃO HOUVER INFORMAÇÕES SUFICIENTES na imagem estática para confirmar um critério (ex.: feedback de carregamento, comportamento dinâmico, mensagens de erro não exibidas, fluxo de desfazer/cancelar, tecnologias assistivas, postura física), classifique explicitamente como "não foi possível avaliar" (nas heurísticas) ou "inconclusivo" / "hipótese / requer teste adicional" (nos problemas) e indique o que seria necessário testar.
4. DIFERENCIE problemas confirmados visualmente ("confirmado visualmente") de hipóteses que dependem de interação real ("hipótese / requer teste adicional").
5. NÃO INVENTE coordenadas numéricas ou citações bibliográficas fictícias (páginas, trechos inexistentes). Utilize apenas os referenciais teóricos indicados:
   - NIELSEN, Jakob. Usability Engineering. Academic Press, 1993.
   - NIELSEN, Jakob. 10 Usability Heuristics for User Interface Design. Nielsen Norman Group.
   - ISO 9241-11:2018. Ergonomics of human-system interaction — Usability: Definitions and concepts.
   - ISO 9241-210:2019. Ergonomics of human-system interaction — Human-centred design for interactive systems.
   - W3C. Web Content Accessibility Guidelines (WCAG) 2.2.
6. ANÁLISE ENTRE TELAS: Se houver múltiplas capturas de tela, avalie tanto cada tela individualmente quanto a consistência visual, tipográfica, cromática e estrutural entre elas.
7. PSICOLOGIA DAS CORES: Analise harmonia, contraste texto/fundo, legibilidade, destaque de botões/CTAs, coerência cor-função, dificuldades de percepção (daltonismo/baixa visão), uso excessivo/inadequado e identidade visual. Considere associações psicológicas comuns (vermelho: atenção/urgência/perigo; azul: confiança/segurança/tranquilidade; verde: equilíbrio/segurança/confirmação; amarelo: alerta/atenção; laranja: energia/estímulo; roxo: criatividade/sofisticação; preto: elegância/formalidade; branco: simplicidade/organização) SEM tratá-las como regras universais — contextualize com a finalidade e cultura do site.
8. ERGONOMIA FÍSICA E COGNITIVA:
   - Ergonomia Física: avalie tamanho aparente de botões/áreas clicáveis, espaçamento entre alvos interativos, identificabilidade (affordance), posicionamento de controles, adequação para toque/mobile e organização de campos de formulário. Deixe explícito que postura corporal, esforço muscular e condições reais de uso não podem ser avaliados por screenshots.
   - Ergonomia Cognitiva: avalie densidade informacional, sobrecarga cognitiva, hierarquia visual, clareza de textos/rótulos/instruções, organização de menus, localizabilidade, carga de memória, complexidade de navegação e consistência visual.
9. GRAVIDADE: Classifique considerando o impacto provável no usuário ("Crítico", "Alto", "Médio", "Baixo", "Observação" ou "Não aplicável").
10. Responda EXCLUSIVAMENTE em Português do Brasil (pt-BR), em tom técnico-acadêmico claro e objetivo, retornando APENAS um objeto JSON válido aderente ao esquema solicitado."""


def _build_user_prompt(
    *,
    site_name: str,
    evaluation_context: str,
    images: list[ProcessedImage],
) -> str:
    pages_desc = "\n".join(
        f"- Tela {idx}: Rótulo='{img.label}' | Tipo='{img.page_type}' | Arquivo='{img.filename}' | "
        f"Resolução={img.width}x{img.height}px | Cores predominantes={', '.join(img.dominant_colors)}"
        for idx, img in enumerate(images, start=1)
    )
    heuristics_list = "\n".join(
        f"  {item['number']}. {item['name']}" for item in NIELSEN_HEURISTICS_CATALOG
    )

    return f"""Realize uma avaliação completa de usabilidade e experiência do usuário (UX) das capturas de tela anexadas.

DADOS DA AVALIAÇÃO:
- Nome do site: {site_name}
- Quantidade de capturas enviadas: {len(images)}
- Contexto adicional informado pelo avaliador: {evaluation_context or "Não informado."}
- Páginas enviadas:
{pages_desc}

AS 10 HEURÍSTICAS DE NIELSEN A AVALIAR (todas as 10 devem constar no JSON, numeradas de 1 a 10):
{heuristics_list}

FORMATO OBRIGATÓRIO DO JSON DE RESPOSTA:
{{
  "executive_summary": {{
    "overall_quality_summary": "Visão geral fundamentada da qualidade da interface.",
    "positive_aspects": ["Aspecto positivo observado com referência à tela"],
    "main_problems_summary": ["Síntese dos principais achados"],
    "cross_screen_consistency_summary": "Análise da consistência visual e estrutural entre as telas (ou informe quando apenas 1 tela foi enviada).",
    "limitations_and_inconclusive_notes": "Limitações inerentes à análise estática por capturas de tela e o que exigiria teste interativo."
  }},
  "nielsen_heuristics": [
    {{
      "number": 1,
      "name": "Visibilidade do status do sistema",
      "evidences": ["Evidência visual concreta observada na captura X"],
      "problems_identified": ["Problema concreto ou lista vazia se adequado/não avaliável"],
      "severity": "Crítico | Alto | Médio | Baixo | Observação | Não aplicável",
      "improvement_suggestion": "Sugestão diretamente vinculada às evidências/problemas (ou recomendação preventiva).",
      "status": "adequado | problema identificado | não foi possível avaliar",
      "limitation_note": "Quando aplicável, indique que aspectos dinâmicos não podem ser confirmados por captura estática."
    }}
  ],
  "color_psychology": {{
    "overview": "Análise global da paleta, harmonia, legibilidade e adequação contextual.",
    "palette_and_identity_consistency": "Avaliação da consistência cromática e identidade visual entre elementos/telas.",
    "contrast_and_accessibility_summary": "Avaliação visual de contraste e percepção de cores à luz da WCAG 2.2 (indicando necessidade de aferição exata quando aplicável).",
    "color_problems": [
      {{
        "element_analyzed": "Elemento específico observado",
        "screenshot_ref": "Rótulo da captura de tela de origem",
        "colors_identified": ["Ex.: #FFFFFF, azul escuro no fundo"],
        "visual_problem": "Descrição objetiva do problema visual observado",
        "ux_impact": "Impacto provável na experiência e acessibilidade do usuário",
        "color_psychology_basis": "Fundamentação contextual na psicologia das cores",
        "accessibility_note": "Observação relacionada à WCAG 2.2 / percepção visual",
        "severity": "Crítico | Alto | Médio | Baixo | Observação",
        "improvement_suggestion": "Sugestão prática de melhoria"
      }}
    ]
  }},
  "ergonomics": {{
    "physical_ergonomics": {{
      "summary": "Síntese da ergonomia física aparente (tamanhos de alvo, espaçamentos, affordance, formulários, adequação móvel).",
      "limitations": "Declaração explícita de que postura corporal, esforço muscular e condições físicas reais do ambiente não podem ser avaliados apenas por capturas de tela.",
      "findings": [
        {{
          "element_analyzed": "Elemento interativo / área clicável / formulário",
          "screenshot_ref": "Rótulo da captura de origem",
          "aspect_evaluated": "Ex.: Tamanho de alvo clicável / Espaçamento / Adequação móvel / Organização de formulário",
          "problem_identified": "Descrição objetiva baseada em evidência visual",
          "physical_impact": "Dificuldade provável de interação física ou toque",
          "theoretical_basis": "Fundamentação (ex.: ISO 9241-11:2018, ISO 9241-210:2019, WCAG 2.2)",
          "severity": "Crítico | Alto | Médio | Baixo | Observação",
          "improvement_suggestion": "Sugestão de ajuste dimensional, de espaçamento ou posicionamento"
        }}
      ]
    }},
    "cognitive_ergonomics": {{
      "summary": "Síntese da carga cognitiva, hierarquia visual, clareza informacional e navegabilidade aparente.",
      "findings": [
        {{
          "element_analyzed": "Seção, menu, texto ou conjunto informacional",
          "screenshot_ref": "Rótulo da captura de origem",
          "problem_identified": "Problema identificado visualmente",
          "cognitive_consequence": "Consequência cognitiva provável (sobrecarga, dúvida, esforço de memorização, desorientação)",
          "theoretical_basis": "Fundamentação teórica em IHM/ergonomia cognitiva",
          "severity": "Crítico | Alto | Médio | Baixo | Observação",
          "improvement_suggestion": "Sugestão objetiva de melhoria"
        }}
      ]
    }}
  }},
  "problems": [
    {{
      "id": "PROB-001",
      "title": "Título conciso do problema",
      "source_screenshot": "Rótulo da captura de tela de origem (ou 'Múltiplas telas')",
      "visual_region": "Região ou elemento visual relacionado (ex.: cabeçalho superior, formulário de login, rodapé) — sem inventar coordenadas",
      "description": "Descrição técnica fundamentada exclusivamente no que é visível",
      "theoretical_basis": "Referencial teórico (Heurística de Nielsen, Psicologia das Cores, ISO 9241-11/210, WCAG 2.2)",
      "category": "Heurísticas de Nielsen | Psicologia das Cores | Ergonomia Física | Ergonomia Cognitiva",
      "severity": "Crítico | Alto | Médio | Baixo | Observação",
      "verification_status": "confirmado visualmente | hipótese / requer teste adicional | inconclusivo",
      "ux_impact": "Impacto provável na usabilidade e experiência do usuário",
      "improvement_suggestion": "Sugestão de melhoria diretamente relacionada ao problema"
    }}
  ],
  "general_recommendations": [
    {{
      "priority_order": 1,
      "severity": "Crítico | Alto | Médio | Baixo | Observação",
      "title": "Título da recomendação priorizada",
      "action": "Ação recomendada de forma clara e executável",
      "expected_benefit": "Benefício esperado na usabilidade e UX",
      "related_problem_ids": ["PROB-001"]
    }}
  ],
  "conclusion": "Conclusão acadêmica formal sintetizando os resultados obtidos, os limites da avaliação estática e como as melhorias propostas contribuem para a eficácia, eficiência e satisfação (ISO 9241-11:2018)."
}}"""


def _coerce_severity(value: Any, default: SeverityLevel = "Médio") -> SeverityLevel:
    if isinstance(value, str):
        normalized = value.strip()
        for candidate in VALID_SEVERITIES:
            if candidate.lower() == normalized.lower():
                return candidate  # type: ignore[return-value]
    return default


def _coerce_heuristic_status(value: Any) -> HeuristicStatus:
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in VALID_HEURISTIC_STATUSES:
            return normalized  # type: ignore[return-value]
        if "problema" in normalized:
            return "problema identificado"
        if "adequado" in normalized:
            return "adequado"
    return "não foi possível avaliar"


def _coerce_verification_status(value: Any) -> VerificationStatus:
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in VALID_VERIFICATION_STATUSES:
            return normalized  # type: ignore[return-value]
        if "hip" in normalized or "teste" in normalized:
            return "hipótese / requer teste adicional"
        if "inconclus" in normalized:
            return "inconclusivo"
    return "confirmado visualmente"


def _coerce_category(value: Any) -> ProblemCategory:
    if isinstance(value, str):
        normalized = value.strip().lower()
        for candidate in VALID_CATEGORIES:
            if candidate.lower() == normalized:
                return candidate  # type: ignore[return-value]
        if "cor" in normalized:
            return "Psicologia das Cores"
        if "físic" in normalized or "fisic" in normalized:
            return "Ergonomia Física"
        if "cognitiv" in normalized:
            return "Ergonomia Cognitiva"
    return "Heurísticas de Nielsen"


def _as_str_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def normalize_report_payload(
    *,
    raw_ai_data: dict[str, Any],
    evaluation_id: str,
    site_name: str,
    evaluation_context: str,
    images: list[ProcessedImage],
    provider_name: str,
    model_name: str,
) -> UsabilityReport:
    """Normaliza e valida o JSON retornado pela IA garantindo aderência integral ao esquema acadêmico."""
    evaluated_pages = [
        EvaluatedScreenInfo(
            screen_id=img.screen_id,
            label=img.label,
            page_type=img.page_type,
            filename=img.filename,
            image_format=img.image_format,
            width=img.width,
            height=img.height,
            size_bytes=img.size_bytes,
            dominant_colors=img.dominant_colors,
        )
        for img in images
    ]

    identification = EvaluationIdentification(
        site_name=site_name.strip() or "Não informado",
        evaluation_date=datetime.now().strftime("%d/%m/%Y %H:%M"),
        screenshot_count=len(images),
        evaluated_pages=evaluated_pages,
        ai_provider=provider_name,
        ai_model=model_name,
        evaluation_context=evaluation_context.strip(),
    )

    raw_exec = raw_ai_data.get("executive_summary") or {}
    executive_summary = ExecutiveSummary(
        overall_quality_summary=str(
            raw_exec.get("overall_quality_summary")
            or "Análise visual concluída a partir das capturas de tela enviadas."
        ).strip(),
        positive_aspects=_as_str_list(raw_exec.get("positive_aspects")),
        main_problems_summary=_as_str_list(raw_exec.get("main_problems_summary")),
        cross_screen_consistency_summary=str(
            raw_exec.get("cross_screen_consistency_summary")
            or (
                "Apenas uma captura de tela foi enviada; a consistência entre páginas não pôde ser comparada."
                if len(images) == 1
                else "Consistência visual avaliada entre as múltiplas capturas enviadas."
            )
        ).strip(),
        limitations_and_inconclusive_notes=str(
            raw_exec.get("limitations_and_inconclusive_notes")
            or "Capturas de tela estáticas não permitem comprovar comportamentos dinâmicos, estados de carregamento, interações reais ou suporte integral a tecnologias assistivas."
        ).strip(),
    )

    # Garante as 10 heurísticas de Nielsen na ordem exata 1..10
    raw_heuristics = raw_ai_data.get("nielsen_heuristics") or []
    heuristics_by_num: dict[int, dict[str, Any]] = {}
    for item in raw_heuristics:
        if isinstance(item, dict) and item.get("number") is not None:
            try:
                num = int(item["number"])
                if 1 <= num <= 10:
                    heuristics_by_num[num] = item
            except (TypeError, ValueError):
                continue

    normalized_heuristics: list[HeuristicEvaluationItem] = []
    for catalog_item in NIELSEN_HEURISTICS_CATALOG:
        num = int(catalog_item["number"])
        raw_h = heuristics_by_num.get(num, {})
        status = _coerce_heuristic_status(raw_h.get("status"))
        problems = _as_str_list(raw_h.get("problems_identified"))
        if status == "adequado" and not problems:
            default_sev: SeverityLevel = "Não aplicável"
        elif status == "não foi possível avaliar" and not problems:
            default_sev = "Não aplicável"
        else:
            default_sev = "Médio"

        normalized_heuristics.append(
            HeuristicEvaluationItem(
                number=num,
                name=catalog_item["name"],
                description=catalog_item["description"],
                evidences=_as_str_list(raw_h.get("evidences"))
                or ["Não foram identificadas evidências visuais suficientes nas capturas enviadas."],
                problems_identified=problems,
                severity=_coerce_severity(raw_h.get("severity"), default=default_sev),
                improvement_suggestion=str(raw_h.get("improvement_suggestion") or "").strip(),
                status=status,
                limitation_note=str(raw_h.get("limitation_note") or "").strip(),
            )
        )

    # Psicologia das cores
    raw_color = raw_ai_data.get("color_psychology") or {}
    color_problems: list[ColorProblemItem] = []
    for cp in raw_color.get("color_problems") or []:
        if not isinstance(cp, dict):
            continue
        color_problems.append(
            ColorProblemItem(
                element_analyzed=str(cp.get("element_analyzed") or "Elemento não especificado").strip(),
                screenshot_ref=str(cp.get("screenshot_ref") or images[0].label).strip(),
                colors_identified=_as_str_list(cp.get("colors_identified")),
                visual_problem=str(cp.get("visual_problem") or "").strip(),
                ux_impact=str(cp.get("ux_impact") or "").strip(),
                color_psychology_basis=str(cp.get("color_psychology_basis") or "").strip(),
                accessibility_note=str(cp.get("accessibility_note") or "").strip(),
                severity=_coerce_severity(cp.get("severity"), default="Médio"),
                improvement_suggestion=str(cp.get("improvement_suggestion") or "").strip(),
            )
        )

    color_psychology = ColorPsychologyAnalysis(
        overview=str(raw_color.get("overview") or "Análise cromática realizada a partir das capturas enviadas.").strip(),
        palette_and_identity_consistency=str(
            raw_color.get("palette_and_identity_consistency") or ""
        ).strip(),
        contrast_and_accessibility_summary=str(
            raw_color.get("contrast_and_accessibility_summary") or ""
        ).strip(),
        color_problems=color_problems,
    )

    # Ergonomia física e cognitiva
    raw_ergo = raw_ai_data.get("ergonomics") or {}
    raw_phys = raw_ergo.get("physical_ergonomics") or {}
    raw_cog = raw_ergo.get("cognitive_ergonomics") or {}

    phys_findings: list[PhysicalErgonomicsItem] = []
    for pf in raw_phys.get("findings") or []:
        if not isinstance(pf, dict):
            continue
        phys_findings.append(
            PhysicalErgonomicsItem(
                element_analyzed=str(pf.get("element_analyzed") or "Elemento interativo").strip(),
                screenshot_ref=str(pf.get("screenshot_ref") or images[0].label).strip(),
                aspect_evaluated=str(pf.get("aspect_evaluated") or "Interação e alvo clicável").strip(),
                problem_identified=str(pf.get("problem_identified") or "").strip(),
                physical_impact=str(pf.get("physical_impact") or "").strip(),
                theoretical_basis=str(pf.get("theoretical_basis") or "ISO 9241-11:2018 / WCAG 2.2").strip(),
                severity=_coerce_severity(pf.get("severity"), default="Médio"),
                improvement_suggestion=str(pf.get("improvement_suggestion") or "").strip(),
            )
        )

    default_phys_limitation = (
        "Limitação metodológica: postura corporal, esforço muscular, distância visual e condições "
        "ambientais reais de utilização não podem ser avaliados exclusivamente por capturas de tela estáticas."
    )
    physical_ergonomics = PhysicalErgonomicsSection(
        summary=str(raw_phys.get("summary") or "Análise dos aspectos visuais que afetam a interação física.").strip(),
        limitations=str(raw_phys.get("limitations") or default_phys_limitation).strip(),
        findings=phys_findings,
    )

    cog_findings: list[CognitiveErgonomicsItem] = []
    for cf in raw_cog.get("findings") or []:
        if not isinstance(cf, dict):
            continue
        cog_findings.append(
            CognitiveErgonomicsItem(
                element_analyzed=str(cf.get("element_analyzed") or "Estrutura informacional").strip(),
                screenshot_ref=str(cf.get("screenshot_ref") or images[0].label).strip(),
                problem_identified=str(cf.get("problem_identified") or "").strip(),
                cognitive_consequence=str(cf.get("cognitive_consequence") or "").strip(),
                theoretical_basis=str(cf.get("theoretical_basis") or "ISO 9241-210:2019 / Nielsen (1993)").strip(),
                severity=_coerce_severity(cf.get("severity"), default="Médio"),
                improvement_suggestion=str(cf.get("improvement_suggestion") or "").strip(),
            )
        )

    cognitive_ergonomics = CognitiveErgonomicsSection(
        summary=str(raw_cog.get("summary") or "Análise da carga cognitiva, clareza e hierarquia informacional.").strip(),
        findings=cog_findings,
    )

    ergonomics = ErgonomicsAnalysis(
        physical_ergonomics=physical_ergonomics,
        cognitive_ergonomics=cognitive_ergonomics,
    )

    # Lista consolidada de problemas (Seção 5.6)
    problems: list[IdentifiedProblem] = []
    for idx, prob in enumerate(raw_ai_data.get("problems") or [], start=1):
        if not isinstance(prob, dict):
            continue
        problems.append(
            IdentifiedProblem(
                id=str(prob.get("id") or f"PROB-{idx:03d}").strip(),
                title=str(prob.get("title") or f"Problema {idx}").strip(),
                source_screenshot=str(prob.get("source_screenshot") or images[0].label).strip(),
                visual_region=str(prob.get("visual_region") or "Região não especificada").strip(),
                description=str(prob.get("description") or "").strip(),
                theoretical_basis=str(prob.get("theoretical_basis") or "").strip(),
                category=_coerce_category(prob.get("category")),
                severity=_coerce_severity(prob.get("severity"), default="Médio"),
                verification_status=_coerce_verification_status(prob.get("verification_status")),
                ux_impact=str(prob.get("ux_impact") or "").strip(),
                improvement_suggestion=str(prob.get("improvement_suggestion") or "").strip(),
            )
        )

    problems.sort(key=lambda item: SEVERITY_RANK.get(item.severity, 99))

    # Recomendações priorizadas (Seção 5.7)
    recommendations: list[PrioritizedRecommendation] = []
    for idx, rec in enumerate(raw_ai_data.get("general_recommendations") or [], start=1):
        if not isinstance(rec, dict):
            continue
        recommendations.append(
            PrioritizedRecommendation(
                priority_order=idx,
                severity=_coerce_severity(rec.get("severity"), default="Médio"),
                title=str(rec.get("title") or f"Recomendação {idx}").strip(),
                action=str(rec.get("action") or "").strip(),
                expected_benefit=str(rec.get("expected_benefit") or "").strip(),
                related_problem_ids=_as_str_list(rec.get("related_problem_ids")),
            )
        )
    recommendations.sort(key=lambda item: SEVERITY_RANK.get(item.severity, 99))
    for order, rec in enumerate(recommendations, start=1):
        rec.priority_order = order

    # Estatísticas objetivas calculadas deterministicamente
    severity_counts = {lvl: 0 for lvl in ("Crítico", "Alto", "Médio", "Baixo", "Observação")}
    category_counts = {cat: 0 for cat in sorted(VALID_CATEGORIES)}
    for prob in problems:
        if prob.severity in severity_counts:
            severity_counts[prob.severity] += 1
        if prob.category in category_counts:
            category_counts[prob.category] += 1

    heuristic_status_counts = {
        "adequado": 0,
        "problema identificado": 0,
        "não foi possível avaliar": 0,
    }
    for h in normalized_heuristics:
        heuristic_status_counts[h.status] = heuristic_status_counts.get(h.status, 0) + 1

    statistics = EvaluationStatistics(
        total_problems=len(problems),
        severity_counts=severity_counts,
        heuristic_status_counts=heuristic_status_counts,
        category_counts=category_counts,
    )

    conclusion = str(
        raw_ai_data.get("conclusion")
        or "A avaliação visual fundamentada nas heurísticas de Nielsen, na psicologia das cores e na ergonomia física e cognitiva oferece subsídios concretos para aprimorar a eficácia, a eficiência e a satisfação do usuário."
    ).strip()

    return UsabilityReport(
        evaluation_id=evaluation_id,
        identification=identification,
        executive_summary=executive_summary,
        nielsen_heuristics=normalized_heuristics,
        color_psychology=color_psychology,
        ergonomics=ergonomics,
        problems=problems,
        general_recommendations=recommendations,
        conclusion=conclusion,
        academic_references=list(ACADEMIC_REFERENCES),
        statistics=statistics,
    )


async def evaluate_usability(
    *,
    settings: Settings,
    images: list[ProcessedImage],
    site_name: str,
    evaluation_context: str,
    provider: MultimodalAIProvider | None = None,
) -> UsabilityReport:
    """Executa o fluxo completo de avaliação multimodal e gera o relatório normalizado."""
    active_provider = provider or build_ai_provider(settings)
    user_prompt = _build_user_prompt(
        site_name=site_name or "Não informado",
        evaluation_context=evaluation_context,
        images=images,
    )

    raw_ai_data = await active_provider.analyze_screenshots(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        images=images,
        timeout_seconds=settings.ai_request_timeout_seconds,
    )

    evaluation_id = uuid.uuid4().hex[:12]
    return normalize_report_payload(
        raw_ai_data=raw_ai_data,
        evaluation_id=evaluation_id,
        site_name=site_name or "Não informado",
        evaluation_context=evaluation_context,
        images=images,
        provider_name=active_provider.provider_name,
        model_name=active_provider.model_name,
    )
