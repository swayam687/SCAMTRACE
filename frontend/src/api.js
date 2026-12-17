const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function requestJson(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = errBody.detail;
    } catch {
      // Ignore JSON parse errors on non-JSON responses
    }
    throw new Error(detail);
  }

  return res.json();
}

export function fetchHealth() {
  return requestJson("/health");
}

export function fetchSamples() {
  return requestJson("/api/samples");
}

export function fetchCampaigns() {
  return requestJson("/api/campaigns");
}

export function fetchDashboard() {
  return requestJson("/api/dashboard");
}

export function analyzeMessage({
  message,
  categoryFilter = null,
  sourceFilter = null,
  saveToDna = false,
}) {
  return requestJson("/api/analyze", {
    method: "POST",
    body: JSON.stringify({
      message,
      category_filter: categoryFilter || null,
      source_filter: sourceFilter || null,
      save_to_dna: saveToDna,
    }),
  });
}
