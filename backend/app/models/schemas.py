"""Esquemas Pydantic para entrada, análise multimodal e relatório técnico de IHM."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

PageType = Literal[
    "Página inicial",
    "Página de login",
    "Página de cadastro",
    "Página de produtos",
    "Página de contato",
    "Outra página",
]

SeverityLevel = Literal[
    "Crítico",
    "Alto",
    "Médio",
    "Baixo",
    "Observação",
    "Não aplicável",
]

HeuristicStatus = Literal[
    "adequado",
    "problema identificado",
    "não foi possível avaliar",
]

VerificationStatus = Literal[
    "confirmado visualmente",
    "hipótese / requer teste adicional",
    "inconclusivo",
]

ProblemCategory = Literal[
    "Heurísticas de Nielsen",
    "Psicologia das Cores",
    "Ergonomia Física",
    "Ergonomia Cognitiva",
]


NIELSEN_HEURISTICS_CATALOG: list[dict[str, str]] = [
    {
        "number": 1,
        "name": "Visibilidade do status do sistema",
        "description": (
            "O design deve sempre manter os usuários informados sobre o que está acontecendo, "
            "por meio de feedback apropriado em tempo razoável (indicadores de carregamento, "
            "confirmações, estado atual de etapas ou seleções)."
        ),
    },
    {
        "number": 2,
        "name": "Correspondência entre o sistema e o mundo real",
        "description": (
            "O sistema deve falar a linguagem do usuário, com palavras, frases, ícones, símbolos "
            "e conceitos familiares ao público, seguindo convenções do mundo real e ordem lógica."
        ),
    },
    {
        "number": 3,
        "name": "Controle e liberdade do usuário",
        "description": (
            "Usuários frequentemente realizam ações por engano e precisam de uma 'saída de emergência' "
            "claramente marcada (voltar, cancelar, fechar, desfazer) sem percorrer fluxos longos."
        ),
    },
    {
        "number": 4,
        "name": "Consistência e padronização",
        "description": (
            "Os usuários não devem se perguntar se palavras, situações ou ações diferentes significam "
            "a mesma coisa. Cores, tipografia, botões, ícones e menus devem seguir padrões internos e externos."
        ),
    },
    {
        "number": 5,
        "name": "Prevenção de erros",
        "description": (
            "Melhor do que boas mensagens de erro é um design cuidadoso que impeça a ocorrência de "
            "problemas antes que aconteçam, por meio de restrições, avisos preventivos e confirmações."
        ),
    },
    {
        "number": 6,
        "name": "Reconhecimento em vez de memorização",
        "description": (
            "Minimize a carga de memória do usuário tornando objetos, ações, rótulos e opções "
            "visíveis ou facilmente recuperáveis na interface, sem exigir memorização entre telas."
        ),
    },
    {
        "number": 7,
        "name": "Flexibilidade e eficiência de uso",
        "description": (
            "Recursos como atalhos, filtros, busca rápida ou caminhos diretos tornam a interação "
            "mais ágil tanto para usuários iniciantes quanto para experientes."
        ),
    },
    {
        "number": 8,
        "name": "Estética e design minimalista",
        "description": (
            "As interfaces não devem conter informações irrelevantes ou raramente necessárias. "
            "Cada elemento extra compete com as informações relevantes e reduz sua visibilidade relativa."
        ),
    },
    {
        "number": 9,
        "name": "Reconhecimento, diagnóstico e recuperação de erros",
        "description": (
            "Mensagens de erro devem ser expressas em linguagem clara (sem códigos técnicos obscuros), "
            "indicar com precisão o problema e sugerir de forma construtiva uma solução."
        ),
    },
    {
        "number": 10,
        "name": "Ajuda e documentação",
        "description": (
            "É recomendável fornecer orientações, instruções contextuais, dicas de preenchimento, "
            "perguntas frequentes ou canais de ajuda acessíveis quando o usuário precisar de suporte."
        ),
    },
]

ACADEMIC_REFERENCES: list[str] = [
    "NIELSEN, Jakob. Usability Engineering. Academic Press, 1993.",
    "NIELSEN, Jakob. 10 Usability Heuristics for User Interface Design. Nielsen Norman Group.",
    "ISO 9241-11:2018. Ergonomics of human-system interaction — Usability: Definitions and concepts.",
    "ISO 9241-210:2019. Ergonomics of human-system interaction — Human-centred design for interactive systems.",
    "W3C. Web Content Accessibility Guidelines (WCAG) 2.2.",
]


class ScreenMetadataInput(BaseModel):
    """Metadados enviados pelo usuário para cada captura de tela."""

    screen_id: str = Field(..., min_length=1)
    label: str = Field(..., min_length=1, max_length=120)
    page_type: PageType = "Outra página"


class EvaluatedScreenInfo(BaseModel):
    """Dados consolidados de uma captura processada e incluída no relatório."""

    screen_id: str
    label: str
    page_type: str
    filename: str
    image_format: str
    width: int
    height: int
    size_bytes: int
    dominant_colors: list[str] = Field(default_factory=list)


class EvaluationIdentification(BaseModel):
    """Seção 5.1 — Identificação da avaliação."""

    site_name: str
    evaluation_date: str
    screenshot_count: int
    evaluated_pages: list[EvaluatedScreenInfo]
    ai_provider: str
    ai_model: str
    evaluation_context: str = ""


class ExecutiveSummary(BaseModel):
    """Seção 5.2 — Resumo executivo."""

    overall_quality_summary: str
    positive_aspects: list[str] = Field(default_factory=list)
    main_problems_summary: list[str] = Field(default_factory=list)
    cross_screen_consistency_summary: str = ""
    limitations_and_inconclusive_notes: str = ""


class HeuristicEvaluationItem(BaseModel):
    """Seção 3.1 e 5.3 — Avaliação individual de uma heurística de Nielsen."""

    number: int = Field(..., ge=1, le=10)
    name: str
    description: str
    evidences: list[str] = Field(default_factory=list)
    problems_identified: list[str] = Field(default_factory=list)
    severity: SeverityLevel = "Não aplicável"
    improvement_suggestion: str = ""
    status: HeuristicStatus = "não foi possível avaliar"
    limitation_note: str = ""


class ColorProblemItem(BaseModel):
    """Item de problema identificado na análise de psicologia das cores."""

    element_analyzed: str
    screenshot_ref: str
    colors_identified: list[str] = Field(default_factory=list)
    visual_problem: str
    ux_impact: str
    color_psychology_basis: str
    accessibility_note: str = ""
    severity: SeverityLevel = "Médio"
    improvement_suggestion: str


class ColorPsychologyAnalysis(BaseModel):
    """Seção 3.2 e 5.4 — Análise completa de psicologia das cores e acessibilidade."""

    overview: str
    palette_and_identity_consistency: str
    contrast_and_accessibility_summary: str
    color_problems: list[ColorProblemItem] = Field(default_factory=list)


class PhysicalErgonomicsItem(BaseModel):
    """Item avaliado em ergonomia física a partir de evidências visuais."""

    element_analyzed: str
    screenshot_ref: str
    aspect_evaluated: str
    problem_identified: str
    physical_impact: str
    theoretical_basis: str
    severity: SeverityLevel = "Médio"
    improvement_suggestion: str


class PhysicalErgonomicsSection(BaseModel):
    """Subseção de ergonomia física."""

    summary: str
    limitations: str
    findings: list[PhysicalErgonomicsItem] = Field(default_factory=list)


class CognitiveErgonomicsItem(BaseModel):
    """Item avaliado em ergonomia cognitiva."""

    element_analyzed: str
    screenshot_ref: str
    problem_identified: str
    cognitive_consequence: str
    theoretical_basis: str
    severity: SeverityLevel = "Médio"
    improvement_suggestion: str


class CognitiveErgonomicsSection(BaseModel):
    """Subseção de ergonomia cognitiva."""

    summary: str
    findings: list[CognitiveErgonomicsItem] = Field(default_factory=list)


class ErgonomicsAnalysis(BaseModel):
    """Seção 3.3 e 5.5 — Análise de ergonomia física e cognitiva."""

    physical_ergonomics: PhysicalErgonomicsSection
    cognitive_ergonomics: CognitiveErgonomicsSection


class IdentifiedProblem(BaseModel):
    """Seção 5.6 — Problema consolidado e estruturado."""

    id: str
    title: str
    source_screenshot: str
    visual_region: str
    description: str
    theoretical_basis: str
    category: ProblemCategory
    severity: SeverityLevel
    verification_status: VerificationStatus = "confirmado visualmente"
    ux_impact: str
    improvement_suggestion: str


class PrioritizedRecommendation(BaseModel):
    """Seção 5.7 — Recomendação geral priorizada."""

    priority_order: int
    severity: SeverityLevel
    title: str
    action: str
    expected_benefit: str
    related_problem_ids: list[str] = Field(default_factory=list)


class EvaluationStatistics(BaseModel):
    """Métricas objetivas calculadas no backend a partir do relatório."""

    total_problems: int
    severity_counts: dict[str, int]
    heuristic_status_counts: dict[str, int]
    category_counts: dict[str, int]


class UsabilityReport(BaseModel):
    """Relatório técnico completo de avaliação de usabilidade (Seção 5)."""

    evaluation_id: str
    identification: EvaluationIdentification
    executive_summary: ExecutiveSummary
    nielsen_heuristics: list[HeuristicEvaluationItem]
    color_psychology: ColorPsychologyAnalysis
    ergonomics: ErgonomicsAnalysis
    problems: list[IdentifiedProblem] = Field(default_factory=list)
    general_recommendations: list[PrioritizedRecommendation] = Field(default_factory=list)
    conclusion: str
    academic_references: list[str] = Field(default_factory=lambda: list(ACADEMIC_REFERENCES))
    statistics: Optional[EvaluationStatistics] = None
