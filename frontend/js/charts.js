/**
 * Renderização de gráficos SVG acessíveis para o resumo executivo do relatório.
 */

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function renderHorizontalBarChart(items, emptyMessage = "Sem ocorrências registradas.") {
  const total = items.reduce((acc, item) => acc + item.value, 0);
  if (total === 0) {
    return `<p class="muted small-text">${escapeHtml(emptyMessage)}</p>`;
  }

  const maxVal = Math.max(...items.map((item) => item.value), 1);

  return `
    <div class="bar-chart-list" role="list">
      ${items
        .map((item) => {
          const widthPct = Math.round((item.value / maxVal) * 100);
          return `
            <div role="listitem" style="margin-bottom: 10px;">
              <div style="display:flex; justify-content:space-between; font-size:0.84rem; margin-bottom:4px;">
                <span style="font-weight:600; color:#0f172a;">${escapeHtml(item.label)}</span>
                <span style="color:#475569; font-weight:700;">${item.value}</span>
              </div>
              <div style="height:10px; background:#e2e8f0; border-radius:999px; overflow:hidden;">
                <div style="height:100%; width:${widthPct}%; background:${item.color}; border-radius:999px; transition:width 0.4s;"></div>
              </div>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

export function renderDonutChart(segments) {
  const total = segments.reduce((acc, s) => acc + s.value, 0);
  if (total === 0) {
    return `<p class="muted small-text">Sem dados disponíveis.</p>`;
  }

  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  let cumulativeOffset = 0;

  const circles = segments
    .filter((seg) => seg.value > 0)
    .map((seg) => {
      const fraction = seg.value / total;
      const dashLength = fraction * circumference;
      const circle = `
        <circle
          cx="60"
          cy="60"
          r="${radius}"
          fill="transparent"
          stroke="${seg.color}"
          stroke-width="16"
          stroke-dasharray="${dashLength} ${circumference - dashLength}"
          stroke-dashoffset="${-cumulativeOffset}"
          transform="rotate(-90 60 60)"
        />
      `;
      cumulativeOffset += dashLength;
      return circle;
    })
    .join("");

  const legend = segments
    .map(
      (seg) => `
      <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; font-size:0.84rem; margin-bottom:5px;">
        <span style="display:inline-flex; align-items:center; gap:7px;">
          <span style="width:10px; height:10px; border-radius:50%; background:${seg.color}; display:inline-block;"></span>
          <span>${escapeHtml(seg.label)}</span>
        </span>
        <strong>${seg.value}</strong>
      </div>
    `
    )
    .join("");

  return `
    <div style="display:flex; align-items:center; gap:18px; flex-wrap:wrap;">
      <svg width="120" height="120" viewBox="0 0 120 120" aria-label="Gráfico de distribuição das heurísticas">
        <circle cx="60" cy="60" r="${radius}" fill="transparent" stroke="#e2e8f0" stroke-width="16" />
        ${circles}
        <text x="60" y="58" text-anchor="middle" font-size="18" font-weight="800" fill="#0f2744">${total}</text>
        <text x="60" y="73" text-anchor="middle" font-size="9.5" fill="#475569">itens</text>
      </svg>
      <div style="flex:1; min-width:160px;">
        ${legend}
      </div>
    </div>
  `;
}
