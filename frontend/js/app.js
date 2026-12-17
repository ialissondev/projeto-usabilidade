/**
 * Controlador principal da interface web de avaliação de usabilidade.
 */

import { fetchHealth, getPdfDownloadUrl, submitEvaluation } from "./api.js";
import { escapeHtml, renderReport } from "./reportRenderer.js";

const PAGE_TYPE_OPTIONS = [
  "Página inicial",
  "Página de login",
  "Página de cadastro",
  "Página de produtos",
  "Página de contato",
  "Outra página",
];

const ALLOWED_MIME = new Set(["image/png", "image/jpeg", "image/jpg"]);
const ALLOWED_EXT_REGEX = /\.(png|jpe?g)$/i;

const state = {
  screens: [], // { screenId, file, previewUrl, label, pageType }
  limits: {
    maxImages: 10,
    maxImageSizeMb: 10,
  },
  aiConfigured: false,
  currentReport: null,
  progressTimer: null,
};

// Elementos da UI
const aiStatusPill = document.getElementById("aiStatusPill");
const configAlert = document.getElementById("configAlert");
const configAlertMessage = document.getElementById("configAlertMessage");
const uploadLimitsLabel = document.getElementById("uploadLimitsLabel");

const uploadView = document.getElementById("uploadView");
const progressView = document.getElementById("progressView");
const reportView = document.getElementById("reportView");

const siteNameInput = document.getElementById("siteNameInput");
const contextInput = document.getElementById("contextInput");
const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const btnSelectFiles = document.getElementById("btnSelectFiles");
const uploadErrorBox = document.getElementById("uploadErrorBox");
const gallerySection = document.getElementById("gallerySection");
const galleryGrid = document.getElementById("galleryGrid");
const selectedCountEl = document.getElementById("selectedCount");
const btnClearImages = document.getElementById("btnClearImages");
const btnStartAnalysis = document.getElementById("btnStartAnalysis");

const progressBarFill = document.getElementById("progressBarFill");
const progressSubtitle = document.getElementById("progressSubtitle");
const progressStepsList = document.getElementById("progressStepsList");
const elapsedTimer = document.getElementById("elapsedTimer");

const reportMainTitle = document.getElementById("reportMainTitle");
const reportMetaLine = document.getElementById("reportMetaLine");
const reportContainer = document.getElementById("reportContainer");
const btnDownloadPdf = document.getElementById("btnDownloadPdf");
const btnExportJson = document.getElementById("btnExportJson");
const btnNewEvaluation = document.getElementById("btnNewEvaluation");
const btnHeaderNewEval = document.getElementById("btnHeaderNewEval");

const imageModal = document.getElementById("imageModal");
const modalBackdrop = document.getElementById("modalBackdrop");
const modalTitle = document.getElementById("modalTitle");
const modalImage = document.getElementById("modalImage");
const btnCloseModal = document.getElementById("btnCloseModal");

function showView(viewName) {
  uploadView.classList.toggle("hidden", viewName !== "upload");
  progressView.classList.toggle("hidden", viewName !== "progress");
  reportView.classList.toggle("hidden", viewName !== "report");
  btnHeaderNewEval.classList.toggle("hidden", viewName !== "report");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function showUploadError(message) {
  if (!message) {
    uploadErrorBox.classList.add("hidden");
    uploadErrorBox.textContent = "";
    return;
  }
  uploadErrorBox.textContent = message;
  uploadErrorBox.classList.remove("hidden");
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function guessPageType(filename, index) {
  const lower = filename.toLowerCase();
  if (lower.includes("login") || lower.includes("entrar")) return "Página de login";
  if (lower.includes("cadastro") || lower.includes("register") || lower.includes("signup")) {
    return "Página de cadastro";
  }
  if (lower.includes("produto") || lower.includes("product") || lower.includes("loja")) {
    return "Página de produtos";
  }
  if (lower.includes("contato") || lower.includes("contact")) return "Página de contato";
  if (lower.includes("home") || lower.includes("inicio") || lower.includes("index") || index === 0) {
    return "Página inicial";
  }
  return "Outra página";
}

function addFiles(fileList) {
  showUploadError("");
  const incoming = Array.from(fileList || []);
  if (incoming.length === 0) return;

  const errors = [];
  const maxBytes = state.limits.maxImageSizeMb * 1024 * 1024;

  for (const file of incoming) {
    if (state.screens.length >= state.limits.maxImages) {
      errors.push(`Limite máximo de ${state.limits.maxImages} capturas por avaliação atingido.`);
      break;
    }

    const validType =
      ALLOWED_MIME.has(file.type.toLowerCase()) || ALLOWED_EXT_REGEX.test(file.name);
    if (!validType) {
      errors.push(`"${file.name}" não é PNG, JPG ou JPEG.`);
      continue;
    }

    if (file.size === 0) {
      errors.push(`"${file.name}" está vazio.`);
      continue;
    }

    if (file.size > maxBytes) {
      errors.push(`"${file.name}" ultrapassa o limite de ${state.limits.maxImageSizeMb} MB.`);
      continue;
    }

    const index = state.screens.length;
    const screenId = `tela-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    const previewUrl = URL.createObjectURL(file);
    const defaultLabel = `Tela ${index + 1} (${file.name.replace(/\.[^.]+$/, "")})`;

    state.screens.push({
      screenId,
      file,
      previewUrl,
      label: defaultLabel,
      pageType: guessPageType(file.name, index),
    });
  }

  if (errors.length > 0) {
    showUploadError(errors.join(" "));
  }

  renderGallery();
}

function removeScreen(screenId) {
  const idx = state.screens.findIndex((s) => s.screenId === screenId);
  if (idx === -1) return;
  URL.revokeObjectURL(state.screens[idx].previewUrl);
  state.screens.splice(idx, 1);
  renderGallery();
}

function clearAllScreens() {
  for (const screen of state.screens) {
    URL.revokeObjectURL(screen.previewUrl);
  }
  state.screens = [];
  fileInput.value = "";
  showUploadError("");
  renderGallery();
}

function renderGallery() {
  selectedCountEl.textContent = String(state.screens.length);
  gallerySection.classList.toggle("hidden", state.screens.length === 0);
  btnStartAnalysis.disabled = state.screens.length === 0;

  galleryGrid.innerHTML = state.screens
    .map((screen) => {
      const optionsHtml = PAGE_TYPE_OPTIONS.map(
        (opt) =>
          `<option value="${escapeHtml(opt)}" ${opt === screen.pageType ? "selected" : ""}>${escapeHtml(opt)}</option>`
      ).join("");

      return `
        <article class="screen-card" data-screen-id="${escapeHtml(screen.screenId)}">
          <div class="screen-thumb-wrap" data-action="preview">
            <img src="${screen.previewUrl}" alt="${escapeHtml(screen.label)}" />
            <span class="screen-zoom-hint">Ampliar</span>
          </div>
          <div class="screen-card-body">
            <div class="screen-meta-row">
              <span title="${escapeHtml(screen.file.name)}">${escapeHtml(
        screen.file.name.length > 26 ? `${screen.file.name.slice(0, 23)}...` : screen.file.name
      )}</span>
              <span>${formatBytes(screen.file.size)}</span>
            </div>
            <div class="form-field">
              <label>Identificação da tela</label>
              <input type="text" maxlength="120" value="${escapeHtml(screen.label)}" data-field="label" />
            </div>
            <div class="form-field">
              <label>Tipo de página</label>
              <select data-field="pageType">${optionsHtml}</select>
            </div>
            <div class="screen-card-actions">
              <button type="button" class="btn btn-text-danger" data-action="remove">
                Remover imagem
              </button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");

  galleryGrid.querySelectorAll(".screen-card").forEach((card) => {
    const screenId = card.getAttribute("data-screen-id");
    const screen = state.screens.find((s) => s.screenId === screenId);
    if (!screen) return;

    card.querySelector('[data-action="preview"]').addEventListener("click", () => {
      openImageModal(screen.previewUrl, screen.label);
    });

    card.querySelector('[data-action="remove"]').addEventListener("click", () => {
      removeScreen(screenId);
    });

    card.querySelector('[data-field="label"]').addEventListener("input", (event) => {
      screen.label = event.target.value;
    });

    card.querySelector('[data-field="pageType"]').addEventListener("change", (event) => {
      screen.pageType = event.target.value;
    });
  });
}

function openImageModal(src, title) {
  modalImage.src = src;
  modalTitle.textContent = title || "Visualização da Captura";
  imageModal.classList.remove("hidden");
}

function closeImageModal() {
  imageModal.classList.add("hidden");
  modalImage.src = "";
}

function startProgressFeedback() {
  const startMs = Date.now();
  const steps = Array.from(progressStepsList.querySelectorAll("li"));
  const subtitles = [
    "Validando imagens e extraindo paletas cromáticas...",
    "Inspecionando evidências visuais para as 10 Heurísticas de Nielsen...",
    "Avaliando Psicologia das Cores e Ergonomia Física e Cognitiva...",
    "Estruturando relatório técnico e priorizando recomendações...",
  ];

  const updateProgress = () => {
    const elapsedSec = Math.floor((Date.now() - startMs) / 1000);
    elapsedTimer.textContent = `${elapsedSec}s`;

    let activeStepIdx = 0;
    let pct = 20;
    if (elapsedSec >= 3) {
      activeStepIdx = 1;
      pct = 45;
    }
    if (elapsedSec >= 8) {
      activeStepIdx = 2;
      pct = 72;
    }
    if (elapsedSec >= 15) {
      activeStepIdx = 3;
      pct = 90;
    }

    progressBarFill.style.width = `${pct}%`;
    progressSubtitle.textContent = subtitles[activeStepIdx];

    steps.forEach((li, idx) => {
      li.classList.toggle("done", idx < activeStepIdx);
      li.classList.toggle("active", idx === activeStepIdx);
    });
  };

  updateProgress();
  state.progressTimer = window.setInterval(updateProgress, 500);
}

function stopProgressFeedback() {
  if (state.progressTimer) {
    window.clearInterval(state.progressTimer);
    state.progressTimer = null;
  }
}

async function handleStartAnalysis() {
  if (state.screens.length === 0) {
    showUploadError("Selecione ao menos uma captura de tela antes de iniciar a avaliação.");
    return;
  }

  showUploadError("");
  showView("progress");
  startProgressFeedback();

  try {
    const report = await submitEvaluation({
      screens: state.screens,
      siteName: siteNameInput.value,
      evaluationContext: contextInput.value,
    });

    stopProgressFeedback();
    progressBarFill.style.width = "100%";
    state.currentReport = report;

    const localScreensMap = new Map(state.screens.map((s) => [s.screenId, s]));
    reportMainTitle.textContent =
      report.identification.site_name !== "Não informado"
        ? `Avaliação de Usabilidade — ${report.identification.site_name}`
        : "Relatório Técnico de Avaliação de Usabilidade";
    reportMetaLine.textContent = `Data: ${report.identification.evaluation_date} • ${report.identification.screenshot_count} captura(s) analisada(s) • Modelo: ${report.identification.ai_provider} (${report.identification.ai_model})`;

    renderReport(reportContainer, report, localScreensMap, openImageModal);
    showView("report");
  } catch (err) {
    stopProgressFeedback();
    showView("upload");
    showUploadError(err.message || "Falha ao processar a avaliação de usabilidade.");
  }
}

function handleNewEvaluation() {
  state.currentReport = null;
  siteNameInput.value = "";
  contextInput.value = "";
  clearAllScreens();
  showView("upload");
}

function handleDownloadPdf() {
  if (!state.currentReport) return;
  const url = getPdfDownloadUrl(state.currentReport.evaluation_id);
  window.open(url, "_blank", "noopener");
}

function handleExportJson() {
  if (!state.currentReport) return;
  const blob = new Blob([JSON.stringify(state.currentReport, null, 2)], {
    type: "application/json;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `relatorio-usabilidade-${state.currentReport.evaluation_id}.json`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

async function initHealthStatus() {
  try {
    const data = await fetchHealth();
    const ai = data.ai || {};
    state.aiConfigured = Boolean(ai.configured);

    if (ai.limits) {
      state.limits.maxImages = ai.limits.max_images || 10;
      state.limits.maxImageSizeMb = ai.limits.max_image_size_mb || 10;
      uploadLimitsLabel.textContent = `Até ${state.limits.maxImages} imagens • máx. ${state.limits.maxImageSizeMb} MB cada`;
    }

    if (ai.configured) {
      aiStatusPill.textContent = `IA Ativa: ${ai.provider} (${ai.model})`;
      aiStatusPill.className = "status-pill status-ok";
      configAlert.classList.add("hidden");
    } else {
      aiStatusPill.textContent = `IA Pendente (${ai.provider || "não configurada"})`;
      aiStatusPill.className = "status-pill status-warn";
      configAlertMessage.textContent = `Nenhuma chave de API está configurada para o provedor "${ai.provider}". Defina a variável de ambiente correspondente no arquivo .env do servidor (consulte o README.md) para executar avaliações reais.`;
      configAlert.classList.remove("hidden");
    }
  } catch {
    aiStatusPill.textContent = "Servidor indisponível";
    aiStatusPill.className = "status-pill status-warn";
  }
}

function bindEvents() {
  btnSelectFiles.addEventListener("click", (e) => {
    e.stopPropagation();
    fileInput.click();
  });

  dropZone.addEventListener("click", () => fileInput.click());
  dropZone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });

  fileInput.addEventListener("change", (e) => {
    addFiles(e.target.files);
    fileInput.value = "";
  });

  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("drag-over");
  });

  dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("drag-over");
  });

  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("drag-over");
    addFiles(e.dataTransfer.files);
  });

  btnClearImages.addEventListener("click", clearAllScreens);
  btnStartAnalysis.addEventListener("click", handleStartAnalysis);
  btnNewEvaluation.addEventListener("click", handleNewEvaluation);
  btnHeaderNewEval.addEventListener("click", handleNewEvaluation);
  btnDownloadPdf.addEventListener("click", handleDownloadPdf);
  btnExportJson.addEventListener("click", handleExportJson);

  btnCloseModal.addEventListener("click", closeImageModal);
  modalBackdrop.addEventListener("click", closeImageModal);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !imageModal.classList.contains("hidden")) {
      closeImageModal();
    }
  });
}

bindEvents();
initHealthStatus();
