/**
 * Couche d'accès à l'API CyberWatch AI.
 * Chaque fonction fait un fetch() et renvoie du JSON déjà parsé.
 * Toutes les fonctions sont asynchrones (async/await).
 */

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch (_) {
      // pas de corps JSON, on garde statusText
    }
    throw new Error(detail);
  }

  // 204 No Content -> pas de corps à parser
  if (response.status === 204) return null;
  return response.json();
}

const api = {
  // --- Dashboard ---
  getDashboardStats: () => apiRequest("/dashboard"),
  triggerRefresh: () => apiRequest("/refresh", { method: "POST" }),
  summarizeArticle: (articleId) =>
    apiRequest("/summarize", {
      method: "POST",
      body: JSON.stringify({ article_id: articleId }),
    }),
  getCategories: () => apiRequest("/categories"),

  // --- Articles ---
  getArticles: (filters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        params.set(key, value);
      }
    });
    const query = params.toString();
    return apiRequest(`/articles${query ? `?${query}` : ""}`);
  },
  getArticle: (id) => apiRequest(`/articles/${id}`),

  // --- Sources ---
  getSources: () => apiRequest("/sources"),
  createSource: (source) =>
    apiRequest("/sources", {
      method: "POST",
      body: JSON.stringify(source),
    }),
  toggleSource: (id) => apiRequest(`/sources/${id}/toggle`, { method: "PATCH" }),
  deleteSource: (id) => apiRequest(`/sources/${id}`, { method: "DELETE" }),
};
