/**
 * Camada de comunicação HTTP com a API do backend.
 */

export async function fetchHealth() {
  const response = await fetch("/api/health");
  if (!response.ok) {
    throw new Error("Não foi possível verificar o estado do servidor.");
  }
  return response.json();
}

export async function submitEvaluation({ screens, siteName, evaluationContext }) {
  const formData = new FormData();
  const metadataPayload = [];

  for (const screen of screens) {
    formData.append("files", screen.file, screen.file.name);
    metadataPayload.push({
      screen_id: screen.screenId,
      label: screen.label.trim() || screen.file.name,
      page_type: screen.pageType,
    });
  }

  formData.append("screens_metadata", JSON.stringify(metadataPayload));
  formData.append("site_name", siteName.trim());
  formData.append("evaluation_context", evaluationContext.trim());

  const response = await fetch("/api/evaluate", {
    method: "POST",
    body: formData,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const detail =
      (data && (data.detail || data.message)) ||
      `Erro HTTP ${response.status} ao processar a avaliação.`;
    throw new Error(detail);
  }

  return data;
}

export function getPdfDownloadUrl(evaluationId) {
  return `/api/evaluations/${encodeURIComponent(evaluationId)}/pdf`;
}
