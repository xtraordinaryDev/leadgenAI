const TOKEN_KEY = "leadgen_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request(path, { method = "GET", body, headers = {} } = {}) {
  const token = getToken();
  const response = await fetch(path, {
    method,
    headers: {
      ...(body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      detail = data.detail || detail;
    } catch {
      /* non-JSON error body */
    }
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

export const api = {
  register: (body) => request("/api/auth/register", { method: "POST", body }),
  login: (body) => request("/api/auth/login", { method: "POST", body }),
  demoLogin: () => request("/api/auth/demo", { method: "POST" }),
  me: () => request("/api/auth/me"),
  meta: () => request("/api/meta"),
  startSearch: (body) => request("/api/search", { method: "POST", body }),
  searchStep: (jobId) => request(`/api/search/${jobId}/step`, { method: "POST" }),
  leads: (params) => request(`/api/leads?${new URLSearchParams(params)}`),
  setStatus: (leadId, status) =>
    request(`/api/leads/${leadId}`, { method: "PATCH", body: { status } }),
  sendEmail: (leadId, body) =>
    request(`/api/leads/${leadId}/send`, { method: "POST", body }),
  exportUrl: (params) => `/api/leads/export?${new URLSearchParams(params)}`,
};

export async function downloadCsv(params) {
  const token = getToken();
  const response = await fetch(api.exportUrl(params), {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error("Export failed");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "leads.csv";
  link.click();
  URL.revokeObjectURL(url);
}
