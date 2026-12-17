"""Gerador de relatório técnico acadêmico em formato PDF com ReportLab."""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.app.models.schemas import UsabilityReport

PRIMARY_COLOR = colors.HexColor("#1E3A5F")
ACCENT_COLOR = colors.HexColor("#2563EB")
SLATE_BG = colors.HexColor("#F1F5F9")
BORDER_COLOR = colors.HexColor("#CBD5E1")
TEXT_DARK = colors.HexColor("#0F172A")
TEXT_MUTED = colors.HexColor("#475569")

SEVERITY_COLORS = {
    "Crítico": colors.HexColor("#DC2626"),
    "Alto": colors.HexColor("#EA580C"),
    "Médio": colors.HexColor("#D97706"),
    "Baixo": colors.HexColor("#0284C7"),
    "Observação": colors.HexColor("#64748B"),
    "Não aplicável": colors.HexColor("#94A3B8"),
}


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    safe = escape(text or "").replace("\n", "<br/>")
    return Paragraph(safe, style)


def _add_page_chrome(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(TEXT_MUTED)
    canvas.drawString(2 * cm, 1.3 * cm, "Relatório Técnico de Avaliação de Usabilidade — IHM")
    canvas.drawRightString(A4[0] - 2 * cm, 1.3 * cm, f"Página {doc.page}")
    canvas.restoreState()


def generate_report_pdf(report: UsabilityReport) -> bytes:
    """Gera o relatório completo em PDF e retorna seus bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"Avaliação de Usabilidade - {report.identification.site_name}",
        author="Sistema Inteligente de Avaliação de Usabilidade (IHM)",
    )

    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=24,
        textColor=PRIMARY_COLOR,
        alignment=TA_LEFT,
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=14,
        textColor=TEXT_MUTED,
        spaceAfter=14,
    )
    h1_style = ParagraphStyle(
        "SectionH1",
        parent=base["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=13.5,
        leading=18,
        textColor=PRIMARY_COLOR,
        spaceBefore=14,
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=ACCENT_COLOR,
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyTextAcademic",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=TEXT_DARK,
        alignment=TA_JUSTIFY,
        spaceAfter=5,
    )
    cell_style = ParagraphStyle(
        "TableCell",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=TEXT_DARK,
        alignment=TA_LEFT,
    )
    cell_bold = ParagraphStyle(
        "TableCellBold",
        parent=cell_style,
        fontName="Helvetica-Bold",
    )
    note_style = ParagraphStyle(
        "CalloutNote",
        parent=body_style,
        fontSize=9,
        leading=12.5,
        textColor=TEXT_MUTED,
    )

    story: list = []

    # Cabeçalho principal
    story.append(_p("Relatório Técnico de Avaliação de Usabilidade e UX", title_style))
    story.append(
        _p(
            "Avaliação Heurística, Psicologia das Cores e Ergonomia Física e Cognitiva em Interação Homem-Máquina (IHM)",
            subtitle_style,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY_COLOR, spaceAfter=12))

    # 5.1 Identificação da Avaliação
    story.append(_p("1. Identificação da Avaliação", h1_style))
    ident = report.identification
    ident_rows = [
        [_p("Site analisado", cell_bold), _p(ident.site_name, cell_style)],
        [_p("Data da avaliação", cell_bold), _p(ident.evaluation_date, cell_style)],
        [_p("Capturas analisadas", cell_bold), _p(str(ident.screenshot_count), cell_style)],
        [_p("Modelo multimodal", cell_bold), _p(f"{ident.ai_provider} ({ident.ai_model})", cell_style)],
    ]
    if ident.evaluation_context:
        ident_rows.append([_p("Contexto informado", cell_bold), _p(ident.evaluation_context, cell_style)])

    ident_table = Table(ident_rows, colWidths=[4.5 * cm, 12.5 * cm])
    ident_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SLATE_BG),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(ident_table)
    story.append(Spacer(1, 8))

    # Páginas avaliadas
    page_rows = [
        [
            _p("Rótulo da Tela", cell_bold),
            _p("Tipo de Página", cell_bold),
            _p("Arquivo", cell_bold),
            _p("Dimensões", cell_bold),
        ]
    ]
    for pg in ident.evaluated_pages:
        page_rows.append(
            [
                _p(pg.label, cell_style),
                _p(pg.page_type, cell_style),
                _p(pg.filename, cell_style),
                _p(f"{pg.width}x{pg.height}px ({pg.image_format})", cell_style),
            ]
        )
    pages_table = Table(page_rows, colWidths=[4.5 * cm, 4 * cm, 5 * cm, 3.5 * cm])
    pages_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_COLOR),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    # Fix header text color inside Paragraphs
    pages_table._cellvalues[0] = [
        _p(txt, ParagraphStyle("Hdr", parent=cell_bold, textColor=colors.white))
        for txt in ("Rótulo da Tela", "Tipo de Página", "Arquivo", "Dimensões")
    ]
    story.append(pages_table)

    # 5.2 Resumo Executivo
    story.append(_p("2. Resumo Executivo", h1_style))
    exec_sum = report.executive_summary
    story.append(_p(exec_sum.overall_quality_summary, body_style))

    if exec_sum.positive_aspects:
        story.append(_p("Aspectos positivos observados:", h2_style))
        for item in exec_sum.positive_aspects:
            story.append(_p(f"• {item}", body_style))

    if exec_sum.main_problems_summary:
        story.append(_p("Principais problemas identificados:", h2_style))
        for item in exec_sum.main_problems_summary:
            story.append(_p(f"• {item}", body_style))

    if exec_sum.cross_screen_consistency_summary:
        story.append(_p("Consistência visual entre telas:", h2_style))
        story.append(_p(exec_sum.cross_screen_consistency_summary, body_style))

    if exec_sum.limitations_and_inconclusive_notes:
        story.append(_p("Limitações da análise estática:", h2_style))
        story.append(_p(exec_sum.limitations_and_inconclusive_notes, note_style))

    # 5.3 Heurísticas de Nielsen
    story.append(PageBreak())
    story.append(_p("3. Avaliação das 10 Heurísticas de Jakob Nielsen", h1_style))

    hdr_style = ParagraphStyle("HdrWhite", parent=cell_bold, textColor=colors.white)
    h_rows = [
        [
            _p("#", hdr_style),
            _p("Heurística", hdr_style),
            _p("Situação", hdr_style),
            _p("Gravidade", hdr_style),
            _p("Evidências e Problemas", hdr_style),
            _p("Sugestão de Melhoria", hdr_style),
        ]
    ]
    for h in report.nielsen_heuristics:
        details_parts = []
        if h.evidences:
            details_parts.append("Evidências: " + "; ".join(h.evidences))
        if h.problems_identified:
            details_parts.append("Problemas: " + "; ".join(h.problems_identified))
        if h.limitation_note:
            details_parts.append("Nota: " + h.limitation_note)
        h_rows.append(
            [
                _p(str(h.number), cell_bold),
                _p(h.name, cell_bold),
                _p(h.status, cell_style),
                _p(h.severity, cell_style),
                _p("\n".join(details_parts) or "-", cell_style),
                _p(h.improvement_suggestion or "-", cell_style),
            ]
        )

    h_table = Table(h_rows, colWidths=[0.8 * cm, 3.2 * cm, 2.3 * cm, 1.9 * cm, 5.1 * cm, 3.7 * cm], repeatRows=1)
    h_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_COLOR),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_BG]),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(h_table)

    # 5.4 Psicologia das Cores
    story.append(_p("4. Análise da Psicologia das Cores e Acessibilidade", h1_style))
    cp_sec = report.color_psychology
    story.append(_p(cp_sec.overview, body_style))
    if cp_sec.palette_and_identity_consistency:
        story.append(_p("Consistência cromática e identidade visual:", h2_style))
        story.append(_p(cp_sec.palette_and_identity_consistency, body_style))
    if cp_sec.contrast_and_accessibility_summary:
        story.append(_p("Contraste e percepção visual (WCAG 2.2):", h2_style))
        story.append(_p(cp_sec.contrast_and_accessibility_summary, body_style))

    if cp_sec.color_problems:
        story.append(_p("Achados detalhados sobre o uso das cores:", h2_style))
        for item in cp_sec.color_problems:
            colors_str = ", ".join(item.colors_identified) if item.colors_identified else "Não especificadas"
            story.append(
                _p(
                    f"<b>{escape(item.element_analyzed)}</b> ({escape(item.screenshot_ref)} — Gravidade: {escape(item.severity)})<br/>"
                    f"Cores identificadas: {escape(colors_str)}<br/>"
                    f"Problema visual: {escape(item.visual_problem)}<br/>"
                    f"Impacto na UX: {escape(item.ux_impact)}<br/>"
                    f"Fundamentação: {escape(item.color_psychology_basis)}<br/>"
                    f"Sugestão: {escape(item.improvement_suggestion)}",
                    body_style,
                )
            )

    # 5.5 Ergonomia Física e Cognitiva
    story.append(_p("5. Análise de Ergonomia Física e Cognitiva", h1_style))
    phys = report.ergonomics.physical_ergonomics
    story.append(_p("5.1 Ergonomia Física", h2_style))
    story.append(_p(phys.summary, body_style))
    story.append(_p(f"Limitação da avaliação: {phys.limitations}", note_style))
    for pf in phys.findings:
        story.append(
            _p(
                f"<b>{escape(pf.element_analyzed)}</b> ({escape(pf.screenshot_ref)} | {escape(pf.aspect_evaluated)} | Gravidade: {escape(pf.severity)})<br/>"
                f"Problema: {escape(pf.problem_identified)}<br/>"
                f"Impacto físico: {escape(pf.physical_impact)}<br/>"
                f"Fundamentação: {escape(pf.theoretical_basis)}<br/>"
                f"Sugestão: {escape(pf.improvement_suggestion)}",
                body_style,
            )
        )

    cog = report.ergonomics.cognitive_ergonomics
    story.append(_p("5.2 Ergonomia Cognitiva", h2_style))
    story.append(_p(cog.summary, body_style))
    for cf in cog.findings:
        story.append(
            _p(
                f"<b>{escape(cf.element_analyzed)}</b> ({escape(cf.screenshot_ref)} | Gravidade: {escape(cf.severity)})<br/>"
                f"Problema: {escape(cf.problem_identified)}<br/>"
                f"Consequência cognitiva: {escape(cf.cognitive_consequence)}<br/>"
                f"Fundamentação: {escape(cf.theoretical_basis)}<br/>"
                f"Sugestão: {escape(cf.improvement_suggestion)}",
                body_style,
            )
        )

    # 5.6 Lista de Problemas Identificados
    story.append(PageBreak())
    story.append(_p("6. Lista Consolidada de Problemas Identificados", h1_style))
    if not report.problems:
        story.append(_p("Nenhum problema confirmado visualmente foi registrado nesta avaliação.", body_style))
    else:
        for prob in report.problems:
            sev_hex = SEVERITY_COLORS.get(prob.severity, TEXT_MUTED)
            prob_rows = [
                [
                    _p(f"{prob.id} — {prob.title}", ParagraphStyle("ProbTitle", parent=cell_bold, textColor=colors.white)),
                    _p(prob.severity, ParagraphStyle("ProbSev", parent=cell_bold, textColor=colors.white, alignment=TA_CENTER)),
                ],
                [_p("Captura / Região visual", cell_bold), _p(f"{prob.source_screenshot} — {prob.visual_region}", cell_style)],
                [_p("Categoria / Status", cell_bold), _p(f"{prob.category} | {prob.verification_status}", cell_style)],
                [_p("Descrição do problema", cell_bold), _p(prob.description, cell_style)],
                [_p("Fundamentação teórica", cell_bold), _p(prob.theoretical_basis, cell_style)],
                [_p("Impacto na UX", cell_bold), _p(prob.ux_impact, cell_style)],
                [_p("Sugestão de melhoria", cell_bold), _p(prob.improvement_suggestion, cell_style)],
            ]
            ptable = Table(prob_rows, colWidths=[4.2 * cm, 12.8 * cm])
            ptable.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (0, 0), PRIMARY_COLOR),
                        ("BACKGROUND", (1, 0), (1, 0), sev_hex),
                        ("BACKGROUND", (0, 1), (0, -1), SLATE_BG),
                        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(ptable)
            story.append(Spacer(1, 8))

    # 5.7 Recomendações Gerais Priorizadas
    story.append(_p("7. Recomendações Gerais Priorizadas", h1_style))
    for rec in report.general_recommendations:
        refs = f" (Relacionado a: {', '.join(rec.related_problem_ids)})" if rec.related_problem_ids else ""
        story.append(
            _p(
                f"<b>#{rec.priority_order} [{escape(rec.severity)}] {escape(rec.title)}</b>{escape(refs)}<br/>"
                f"Ação recomendada: {escape(rec.action)}<br/>"
                f"Benefício esperado: {escape(rec.expected_benefit)}",
                body_style,
            )
        )

    # 5.8 Conclusão e Referências
    story.append(_p("8. Conclusão Acadêmica", h1_style))
    story.append(_p(report.conclusion, body_style))

    story.append(_p("9. Referências Bibliográficas", h1_style))
    for ref in report.academic_references:
        story.append(_p(f"• {ref}", body_style))

    doc.build(story, onFirstPage=_add_page_chrome, onLaterPages=_add_page_chrome)
    return buffer.getvalue()
