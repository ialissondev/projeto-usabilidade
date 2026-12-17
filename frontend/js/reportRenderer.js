/**
 * Renderização estruturada do relatório técnico de avaliação de usabilidade (Seções 5.1 a 5.8).
 */

import { renderDonutChart, renderHorizontalBarChart } from "./charts.js";

export function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function severityBadgeClass(severity) {
  const map = {
    Crítico: "sev-critico",
    Alto: "sev-alto",
    Médio: "sev-medio",
    Baixo: "sev-baixo",
    Observação: "sev-observacao",
    "Não aplicável": "sev-na",
  };
  return map[severity] || "sev-na";
}

function heuristicStatusClass(status) {
  if (status === "adequado") return "status-adequado";
  if (status === "problema identificado") return "status-problema";
  return "status-inconclusivo";
}

function renderListItems(items, emptyText) {
  if (!items || items.length === 0) {
    return `<p class="muted small-text">${escapeHtml(emptyText)}</p>`;
  }
  return `<ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`;
}

export function renderReport(container, report, localScreensMap, onOpenPreview) {
  const stats = report.statistics || {
    total_problems: report.problems.length,
    severity_counts: {},
    heuristic_status_counts: {},
    category_counts: {},
  };

  const criticalAndHigh =
    (stats.severity_counts["Crítico"] || 0) + (stats.severity_counts["Alto"] || 0);
  const heuristicsAdequate = stats.heuristic_status_counts["adequado"] || 0;

  const severityChartData = [
    { label: "Crítico", value: stats.severity_counts["Crítico"] || 0, color: "#dc2626" },
    { label: "Alto", value: stats.severity_counts["Alto"] || 0, color: "#ea580c" },
    { label: "Médio", value: stats.severity_counts["Médio"] || 0, color: "#d97706" },
    { label: "Baixo", value: stats.severity_counts["Baixo"] || 0, color: "#0284c7" },
    { label: "Observação", value: stats.severity_counts["Observação"] || 0, color: "#64748b" },
  ];

  const heuristicDonutData = [
    { label: "Adequado", value: stats.heuristic_status_counts["adequado"] || 0, color: "#15803d" },
    {
      label: "Problema identificado",
      value: stats.heuristic_status_counts["problema identificado"] || 0,
      color: "#ea580c",
    },
    {
      label: "Não foi possível avaliar",
      value: stats.heuristic_status_counts["não foi possível avaliar"] || 0,
      color: "#64748b",
    },
  ];

  const categoryChartData = Object.entries(stats.category_counts || {}).map(([label, value], idx) => {
    const palette = ["#1e3a5f", "#2563eb", "#0891b2", "#7c3aed"];
    return { label, value, color: palette[idx % palette.length] };
  });

  // Telas avaliadas (5.1)
  const screensHtml = report.identification.evaluated_pages
    .map((pg) => {
      const localScreen = localScreensMap.get(pg.screen_id);
      const imgTag = localScreen
        ? `<img src="${localScreen.previewUrl}" alt="${escapeHtml(pg.label)}" data-preview-id="${escapeHtml(pg.screen_id)}" />`
        : "";
      const swatches = (pg.dominant_colors || [])
        .map(
          (hex) => `
          <span class="swatch">
            <span class="swatch-dot" style="background:${escapeHtml(hex)};"></span>
            ${escapeHtml(hex)}
          </span>
        `
        )
        .join("");
      return `
        <div class="evaluated-screen-chip">
          ${imgTag}
          <div>
            <strong style="display:block; font-size:0.9rem; color:#0f2744;">${escapeHtml(pg.label)}</strong>
            <span class="muted small-text">${escapeHtml(pg.page_type)} • ${pg.width}×${pg.height}px (${escapeHtml(pg.image_format)})</span>
          </div>
          ${swatches ? `<div class="swatch-row" title="Cores predominantes detectadas">${swatches}</div>` : ""}
        </div>
      `;
    })
    .join("");

  // Heurísticas de Nielsen (5.3)
  const heuristicsTableRows = report.nielsen_heuristics
    .map(
      (h) => `
      <tr>
        <td><strong>${h.number}</strong></td>
        <td>
          <strong>${escapeHtml(h.name)}</strong>
          <div class="muted small-text" style="margin-top:4px;">${escapeHtml(h.description)}</div>
        </td>
        <td><span class="badge ${heuristicStatusClass(h.status)}">${escapeHtml(h.status)}</span></td>
        <td><span class="badge ${severityBadgeClass(h.severity)}">${escapeHtml(h.severity)}</span></td>
        <td>
          <div><strong>Evidências:</strong></div>
          ${renderListItems(h.evidences, "Sem evidências registradas.")}
          ${
            h.problems_identified && h.problems_identified.length > 0
              ? `<div style="margin-top:6px;"><strong>Possíveis problemas:</strong></div>${renderListItems(h.problems_identified, "")}`
              : ""
          }
          ${
            h.limitation_note
              ? `<div class="alert alert-info" style="margin:8px 0 0; padding:8px 10px; font-size:0.82rem;"><strong>Limitação:</strong> ${escapeHtml(h.limitation_note)}</div>`
              : ""
          }
        </td>
        <td>${escapeHtml(h.improvement_suggestion || "Nenhuma ação corretiva necessária com base nas evidências visuais.")}</td>
      </tr>
    `
    )
    .join("");

  // Psicologia das Cores (5.4)
  const colorProblemsHtml =
    report.color_psychology.color_problems.length === 0
      ? `<p class="muted">Nenhum problema cromático confirmado foi identificado nas capturas de tela analisadas.</p>`
      : `<div class="findings-grid">
          ${report.color_psychology.color_problems
            .map((cp) => {
              const colorsTags = (cp.colors_identified || [])
                .map((c) => `<span class="swatch">${escapeHtml(c)}</span>`)
                .join(" ");
              return `
                <article class="finding-card">
                  <div class="finding-card-head">
                    <h4>${escapeHtml(cp.element_analyzed)}</h4>
                    <div class="finding-meta">
                      <span class="badge sev-na">${escapeHtml(cp.screenshot_ref)}</span>
                      <span class="badge ${severityBadgeClass(cp.severity)}">${escapeHtml(cp.severity)}</span>
                    </div>
                  </div>
                  <dl class="finding-dl">
                    <div><dt>Cores identificadas</dt><dd>${colorsTags || "Não especificadas"}</dd></div>
                    <div><dt>Problema observado</dt><dd>${escapeHtml(cp.visual_problem)}</dd></div>
                    <div><dt>Impacto na UX</dt><dd>${escapeHtml(cp.ux_impact)}</dd></div>
                    <div><dt>Psicologia das cores</dt><dd>${escapeHtml(cp.color_psychology_basis)}</dd></div>
                    ${cp.accessibility_note ? `<div><dt>Acessibilidade / WCAG</dt><dd>${escapeHtml(cp.accessibility_note)}</dd></div>` : ""}
                    <div><dt>Sugestão de melhoria</dt><dd>${escapeHtml(cp.improvement_suggestion)}</dd></div>
                  </dl>
                </article>
              `;
            })
            .join("")}
        </div>`;

  // Ergonomia Física e Cognitiva (5.5)
  const physicalFindingsHtml =
    report.ergonomics.physical_ergonomics.findings.length === 0
      ? `<p class="muted">Nenhum problema de ergonomia física aparente foi identificado nas capturas analisadas.</p>`
      : `<div class="findings-grid">
          ${report.ergonomics.physical_ergonomics.findings
            .map(
              (pf) => `
            <article class="finding-card">
              <div class="finding-card-head">
                <h4>${escapeHtml(pf.element_analyzed)} — ${escapeHtml(pf.aspect_evaluated)}</h4>
                <div class="finding-meta">
                  <span class="badge sev-na">${escapeHtml(pf.screenshot_ref)}</span>
                  <span class="badge ${severityBadgeClass(pf.severity)}">${escapeHtml(pf.severity)}</span>
                </div>
              </div>
              <dl class="finding-dl">
                <div><dt>Problema identificado</dt><dd>${escapeHtml(pf.problem_identified)}</dd></div>
                <div><dt>Impacto físico</dt><dd>${escapeHtml(pf.physical_impact)}</dd></div>
                <div><dt>Fundamentação teórica</dt><dd>${escapeHtml(pf.theoretical_basis)}</dd></div>
                <div><dt>Sugestão de melhoria</dt><dd>${escapeHtml(pf.improvement_suggestion)}</dd></div>
              </dl>
            </article>
          `
            )
            .join("")}
        </div>`;

  const cognitiveFindingsHtml =
    report.ergonomics.cognitive_ergonomics.findings.length === 0
      ? `<p class="muted">Nenhum problema de ergonomia cognitiva foi identificado nas capturas analisadas.</p>`
      : `<div class="findings-grid">
          ${report.ergonomics.cognitive_ergonomics.findings
            .map(
              (cf) => `
            <article class="finding-card">
              <div class="finding-card-head">
                <h4>${escapeHtml(cf.element_analyzed)}</h4>
                <div class="finding-meta">
                  <span class="badge sev-na">${escapeHtml(cf.screenshot_ref)}</span>
                  <span class="badge ${severityBadgeClass(cf.severity)}">${escapeHtml(cf.severity)}</span>
                </div>
              </div>
              <dl class="finding-dl">
                <div><dt>Problema identificado</dt><dd>${escapeHtml(cf.problem_identified)}</dd></div>
                <div><dt>Consequência cognitiva</dt><dd>${escapeHtml(cf.cognitive_consequence)}</dd></div>
                <div><dt>Fundamentação teórica</dt><dd>${escapeHtml(cf.theoretical_basis)}</dd></div>
                <div><dt>Sugestão de melhoria</dt><dd>${escapeHtml(cf.improvement_suggestion)}</dd></div>
              </dl>
            </article>
          `
            )
            .join("")}
        </div>`;

  // Opções únicas para filtros de problemas (5.6)
  const screenshotOptions = Array.from(
    new Set(report.problems.map((p) => p.source_screenshot))
  );

  // Recomendações gerais (5.7)
  const recommendationsHtml =
    report.general_recommendations.length === 0
      ? `<p class="muted">Nenhuma recomendação adicional gerada.</p>`
      : `<div class="findings-grid">
          ${report.general_recommendations
            .map(
              (rec) => `
            <article class="finding-card">
              <div class="finding-card-head">
                <h4>#${rec.priority_order} — ${escapeHtml(rec.title)}</h4>
                <div class="finding-meta">
                  <span class="badge ${severityBadgeClass(rec.severity)}">${escapeHtml(rec.severity)}</span>
                  ${
                    rec.related_problem_ids && rec.related_problem_ids.length > 0
                      ? `<span class="badge sev-na">${escapeHtml(rec.related_problem_ids.join(", "))}</span>`
                      : ""
                  }
                </div>
              </div>
              <dl class="finding-dl">
                <div><dt>Ação recomendada</dt><dd>${escapeHtml(rec.action)}</dd></div>
                <div><dt>Benefício esperado</dt><dd>${escapeHtml(rec.expected_benefit)}</dd></div>
              </dl>
            </article>
          `
            )
            .join("")}
        </div>`;

  container.innerHTML = `
    <!-- 5.1 & 5.2 Identificação e Resumo Executivo -->
    <section id="sec-resumo" class="card">
      <h2 class="report-section-title">1. Identificação e Resumo Executivo</h2>

      <div class="kpi-grid">
        <div class="kpi-box">
          <div class="kpi-label">Capturas Analisadas</div>
          <div class="kpi-value">${report.identification.screenshot_count}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Problemas Registrados</div>
          <div class="kpi-value">${stats.total_problems}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Críticos / Altos</div>
          <div class="kpi-value" style="color:${criticalAndHigh > 0 ? "#dc2626" : "#15803d"};">${criticalAndHigh}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Heurísticas Adequadas</div>
          <div class="kpi-value">${heuristicsAdequate}/10</div>
        </div>
      </div>

      <div class="charts-grid">
        <div class="chart-panel">
          <h3>Distribuição por Gravidade</h3>
          ${renderHorizontalBarChart(severityChartData)}
        </div>
        <div class="chart-panel">
          <h3>Situação das 10 Heurísticas de Nielsen</h3>
          ${renderDonutChart(heuristicDonutData)}
        </div>
        <div class="chart-panel">
          <h3>Problemas por Pilar / Categoria</h3>
          ${renderHorizontalBarChart(categoryChartData)}
        </div>
      </div>

      <h3 style="margin:18px 0 8px; color:#0f2744;">Visão Geral da Qualidade da Interface</h3>
      <p>${escapeHtml(report.executive_summary.overall_quality_summary)}</p>

      <div class="meta-inputs-grid" style="margin-top:16px;">
        <div class="chart-panel">
          <h3>Aspectos Positivos Observados</h3>
          ${renderListItems(report.executive_summary.positive_aspects, "Nenhum aspecto positivo listado.")}
        </div>
        <div class="chart-panel">
          <h3>Principais Pontos de Atenção</h3>
          ${renderListItems(report.executive_summary.main_problems_summary, "Nenhum problema crítico destacado.")}
        </div>
      </div>

      <div class="chart-panel" style="margin-top:14px;">
        <h3>Consistência Visual Entre Telas</h3>
        <p style="margin:0;">${escapeHtml(report.executive_summary.cross_screen_consistency_summary)}</p>
      </div>

      <div class="alert alert-info" style="margin-top:14px; margin-bottom:18px;">
        <strong>Escopo e limitações da análise estática:</strong>
        ${escapeHtml(report.executive_summary.limitations_and_inconclusive_notes)}
      </div>

      <h3 style="margin:14px 0 8px; color:#0f2744;">Telas Avaliadas</h3>
      <div class="screens-strip">${screensHtml}</div>
    </section>

    <!-- 5.3 Heurísticas de Nielsen -->
    <section id="sec-nielsen" class="card">
      <h2 class="report-section-title">2. Resultado das 10 Heurísticas de Jakob Nielsen</h2>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th style="width:42px;">#</th>
              <th style="min-width:210px;">Heurística e Princípio</th>
              <th style="min-width:140px;">Situação</th>
              <th style="min-width:110px;">Gravidade</th>
              <th style="min-width:260px;">Evidências e Problemas</th>
              <th style="min-width:210px;">Sugestão de Melhoria</th>
            </tr>
          </thead>
          <tbody>
            ${heuristicsTableRows}
          </tbody>
        </table>
      </div>
    </section>

    <!-- 5.4 Psicologia das Cores -->
    <section id="sec-cores" class="card">
      <h2 class="report-section-title">3. Análise da Psicologia das Cores e Acessibilidade Visual</h2>
      <p>${escapeHtml(report.color_psychology.overview)}</p>
      <div class="meta-inputs-grid" style="margin-bottom:18px;">
        <div class="chart-panel">
          <h3>Consistência da Identidade Visual</h3>
          <p style="margin:0;">${escapeHtml(report.color_psychology.palette_and_identity_consistency || "Avaliada no resumo geral.")}</p>
        </div>
        <div class="chart-panel">
          <h3>Contraste e Percepção (WCAG 2.2)</h3>
          <p style="margin:0;">${escapeHtml(report.color_psychology.contrast_and_accessibility_summary || "Consulte os achados abaixo.")}</p>
        </div>
      </div>
      <h3 style="margin:0 0 12px; color:#0f2744;">Problemas e Observações Cromáticas</h3>
      ${colorProblemsHtml}
    </section>

    <!-- 5.5 Ergonomia Física e Cognitiva -->
    <section id="sec-ergonomia" class="card">
      <h2 class="report-section-title">4. Análise de Ergonomia Física e Cognitiva</h2>
      <div class="tabs-row" role="tablist">
        <button type="button" class="tab-btn active" data-ergo-tab="physical" role="tab" aria-selected="true">
          Ergonomia Física (${report.ergonomics.physical_ergonomics.findings.length})
        </button>
        <button type="button" class="tab-btn" data-ergo-tab="cognitive" role="tab" aria-selected="false">
          Ergonomia Cognitiva (${report.ergonomics.cognitive_ergonomics.findings.length})
        </button>
      </div>

      <div id="ergoPanelPhysical">
        <div class="alert alert-warning">
          <strong>Limitação metodológica (Ergonomia Física):</strong>
          ${escapeHtml(report.ergonomics.physical_ergonomics.limitations)}
        </div>
        <p>${escapeHtml(report.ergonomics.physical_ergonomics.summary)}</p>
        ${physicalFindingsHtml}
      </div>

      <div id="ergoPanelCognitive" class="hidden">
        <p>${escapeHtml(report.ergonomics.cognitive_ergonomics.summary)}</p>
        ${cognitiveFindingsHtml}
      </div>
    </section>

    <!-- 5.6 Lista Consolidada de Problemas -->
    <section id="sec-problemas" class="card">
      <h2 class="report-section-title">5. Lista de Problemas Identificados (${report.problems.length})</h2>
      <div class="filters-bar">
        <div class="form-field">
          <label for="filterSeverity">Filtrar por gravidade</label>
          <select id="filterSeverity">
            <option value="ALL">Todas as gravidades</option>
            <option value="Crítico">Crítico</option>
            <option value="Alto">Alto</option>
            <option value="Médio">Médio</option>
            <option value="Baixo">Baixo</option>
            <option value="Observação">Observação</option>
          </select>
        </div>
        <div class="form-field">
          <label for="filterCategory">Filtrar por categoria</label>
          <select id="filterCategory">
            <option value="ALL">Todas as categorias</option>
            <option value="Heurísticas de Nielsen">Heurísticas de Nielsen</option>
            <option value="Psicologia das Cores">Psicologia das Cores</option>
            <option value="Ergonomia Física">Ergonomia Física</option>
            <option value="Ergonomia Cognitiva">Ergonomia Cognitiva</option>
          </select>
        </div>
        <div class="form-field">
          <label for="filterScreen">Filtrar por captura</label>
          <select id="filterScreen">
            <option value="ALL">Todas as capturas</option>
            ${screenshotOptions.map((opt) => `<option value="${escapeHtml(opt)}">${escapeHtml(opt)}</option>`).join("")}
          </select>
        </div>
      </div>
      <div id="problemsListContainer" class="findings-grid"></div>
    </section>

    <!-- 5.7 Recomendações Gerais -->
    <section id="sec-recomendacoes" class="card">
      <h2 class="report-section-title">6. Recomendações Gerais Priorizadas</h2>
      ${recommendationsHtml}
    </section>

    <!-- 5.8 Conclusão e Referências -->
    <section id="sec-conclusao" class="card">
      <h2 class="report-section-title">7. Conclusão Acadêmica e Referências</h2>
      <p>${escapeHtml(report.conclusion)}</p>
      <h3 style="margin:18px 0 8px; color:#0f2744;">Referências Bibliográficas</h3>
      <ul class="ref-list">
        ${(report.academic_references || []).map((ref) => `<li>${escapeHtml(ref)}</li>`).join("")}
      </ul>
    </section>
  `;

  // Eventos para ampliar thumbnails das telas avaliadas
  container.querySelectorAll("img[data-preview-id]").forEach((imgEl) => {
    imgEl.addEventListener("click", () => {
      const screenId = imgEl.getAttribute("data-preview-id");
      const localScreen = localScreensMap.get(screenId);
      if (localScreen && onOpenPreview) {
        onOpenPreview(localScreen.previewUrl, localScreen.label);
      }
    });
  });

  // Abas de Ergonomia Física / Cognitiva
  const tabBtns = container.querySelectorAll("[data-ergo-tab]");
  const physicalPanel = container.querySelector("#ergoPanelPhysical");
  const cognitivePanel = container.querySelector("#ergoPanelCognitive");
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-ergo-tab");
      tabBtns.forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      if (target === "physical") {
        physicalPanel.classList.remove("hidden");
        cognitivePanel.classList.add("hidden");
      } else {
        physicalPanel.classList.add("hidden");
        cognitivePanel.classList.remove("hidden");
      }
    });
  });

  // Renderização e filtros dinâmicos dos problemas (5.6)
  const problemsListEl = container.querySelector("#problemsListContainer");
  const filterSev = container.querySelector("#filterSeverity");
  const filterCat = container.querySelector("#filterCategory");
  const filterScr = container.querySelector("#filterScreen");

  const renderFilteredProblems = () => {
    const sev = filterSev.value;
    const cat = filterCat.value;
    const scr = filterScr.value;

    const filtered = report.problems.filter((p) => {
      if (sev !== "ALL" && p.severity !== sev) return false;
      if (cat !== "ALL" && p.category !== cat) return false;
      if (scr !== "ALL" && p.source_screenshot !== scr) return false;
      return true;
    });

    if (filtered.length === 0) {
      problemsListEl.innerHTML = `<p class="muted">Nenhum problema corresponde aos filtros selecionados.</p>`;
      return;
    }

    problemsListEl.innerHTML = filtered
      .map(
        (p) => `
        <article class="finding-card">
          <div class="finding-card-head">
            <h4>${escapeHtml(p.id)} — ${escapeHtml(p.title)}</h4>
            <div class="finding-meta">
              <span class="badge ${severityBadgeClass(p.severity)}">${escapeHtml(p.severity)}</span>
              <span class="badge sev-na">${escapeHtml(p.category)}</span>
              <span class="badge ${
                p.verification_status === "confirmado visualmente"
                  ? "status-adequado"
                  : "status-inconclusivo"
              }">${escapeHtml(p.verification_status)}</span>
            </div>
          </div>
          <dl class="finding-dl">
            <div><dt>Captura de origem</dt><dd>${escapeHtml(p.source_screenshot)}</dd></div>
            <div><dt>Região / elemento</dt><dd>${escapeHtml(p.visual_region)}</dd></div>
            <div><dt>Descrição do problema</dt><dd>${escapeHtml(p.description)}</dd></div>
            <div><dt>Fundamentação teórica</dt><dd>${escapeHtml(p.theoretical_basis)}</dd></div>
            <div><dt>Impacto na UX</dt><dd>${escapeHtml(p.ux_impact)}</dd></div>
            <div><dt>Sugestão de melhoria</dt><dd>${escapeHtml(p.improvement_suggestion)}</dd></div>
          </dl>
        </article>
      `
      )
      .join("");
  };

  filterSev.addEventListener("change", renderFilteredProblems);
  filterCat.addEventListener("change", renderFilteredProblems);
  filterScr.addEventListener("change", renderFilteredProblems);
  renderFilteredProblems();
}
