/**
 * app.js — orchestre l'affichage : appelle api.js puis met à jour le DOM.
 */

// --- État local simple ---
const state = {
  articles: [],
  offset: 0,
  limit: 20,
  filters: {},
};

const SEVERITY_LABELS = {
  critique: "Critique",
  eleve: "Élevée",
  moyen: "Moyenne",
  faible: "Faible",
};

// --- Utilitaires ---

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  const div = document.createElement("div");
  div.textContent = String(value);
  return div.innerHTML;
}

function formatDate(isoString) {
  if (!isoString) return "Date inconnue";
  const date = new Date(isoString);
  return date.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function severityLabel(sev) {
  return SEVERITY_LABELS[sev] || "Non évaluée";
}

function setSyncLabel(text) {
  document.getElementById("syncLabel").textContent = text;
}

// --- Dashboard (stats + pouls de la menace) ---

async function loadDashboard() {
  try {
    const stats = await api.getDashboardStats();

    document.getElementById("statArticles").textContent = stats.total_articles;
    document.getElementById("statVulns").textContent = stats.total_cves;
    document.getElementById("statCritical").textContent = stats.critical_articles;
    document.getElementById("statSources").textContent = stats.total_sources_active;

    renderPulseStrip(stats.articles_by_severity);
    setSyncLabel(`Dernière sync : ${new Date().toLocaleTimeString("fr-FR")}`);
  } catch (err) {
    setSyncLabel("Impossible de contacter le backend");
    console.error("Erreur dashboard :", err);
  }
}

function renderPulseStrip(bySeverity) {
  const order = ["critique", "eleve", "moyen", "faible"];
  const total = order.reduce((sum, key) => sum + (bySeverity[key] || 0), 0);

  const strip = document.getElementById("pulseStrip");
  const legend = document.getElementById("pulseLegend");
  strip.innerHTML = "";
  legend.innerHTML = "";

  if (total === 0) {
    strip.innerHTML = `<div class="pulse-segment pulse-segment--empty" style="width:100%"></div>`;
    legend.innerHTML = `<span class="legend-item">Aucun article aujourd'hui</span>`;
    return;
  }

  order.forEach((key) => {
    const count = bySeverity[key] || 0;
    const pct = (count / total) * 100;

    const segment = document.createElement("div");
    segment.className = "pulse-segment";
    segment.dataset.sev = key;
    segment.style.width = `${pct}%`;
    strip.appendChild(segment);

    const legendItem = document.createElement("span");
    legendItem.className = "legend-item";
    legendItem.innerHTML = `<i class="legend-dot" data-sev="${key}"></i>${severityLabel(key)} — ${count}`;
    legend.appendChild(legendItem);
  });
}

// --- Catégories (pour le filtre) ---

async function loadCategories() {
  try {
    const categories = await api.getCategories();
    const select = document.getElementById("fCategory");
    categories.forEach((cat) => {
      const option = document.createElement("option");
      option.value = cat.id;
      option.textContent = cat.name;
      select.appendChild(option);
    });
  } catch (err) {
    console.error("Erreur catégories :", err);
  }
}

// --- Articles ---

async function loadArticles({ append = false } = {}) {
  const list = document.getElementById("articleList");
  const loadMoreBtn = document.getElementById("loadMoreBtn");

  if (!append) {
    state.offset = 0;
    list.innerHTML = `<p class="empty-state">Chargement des articles…</p>`;
  }

  try {
    const articles = await api.getArticles({
      ...state.filters,
      limit: state.limit,
      offset: state.offset,
    });

    if (!append) list.innerHTML = "";

    if (articles.length === 0 && !append) {
      list.innerHTML = `<p class="empty-state">Aucun article ne correspond à ces filtres.</p>`;
      loadMoreBtn.hidden = true;
      return;
    }

    articles.forEach((article) => list.appendChild(renderArticleCard(article)));

    state.offset += articles.length;
    loadMoreBtn.hidden = articles.length < state.limit;
  } catch (err) {
    list.innerHTML = `<p class="empty-state empty-state--error">Erreur de chargement : ${escapeHtml(err.message)}</p>`;
    console.error("Erreur articles :", err);
  }
}

function renderArticleCard(article) {
  const card = document.createElement("article");
  card.className = "article-card";
  card.dataset.sev = article.severity || "inconnu";
  card.tabIndex = 0;

  const cveTags = (article.cve_ids || "")
    .split(",")
    .map((id) => id.trim())
    .filter(Boolean)
    .map((id) => `<span class="tag tag-cve">${escapeHtml(id)}</span>`)
    .join("");

  card.innerHTML = `
    <div class="article-sev-bar" data-sev="${escapeHtml(article.severity || "inconnu")}"></div>
    <div class="article-body">
      <h3 class="article-title">${escapeHtml(article.title)}</h3>
      <p class="article-summary">${escapeHtml(article.summary_fr || article.summary || "Résumé non disponible.")}</p>
      <div class="article-meta">
        <span class="badge" data-sev="${escapeHtml(article.severity || "inconnu")}">${severityLabel(article.severity)}</span>
        ${article.cvss_score ? `<span class="tag tag-mono">CVSS ${escapeHtml(article.cvss_score)}</span>` : ""}
        ${cveTags}
        <span class="article-date">${formatDate(article.published_at || article.created_at)}</span>
      </div>
    </div>
  `;

  card.addEventListener("click", () => openArticleDetail(article.id));
  card.addEventListener("keydown", (e) => {
    if (e.key === "Enter") openArticleDetail(article.id);
  });

  return card;
}

// --- Détail d'un article ---

async function openArticleDetail(articleId) {
  const overlay = document.getElementById("detailOverlay");
  const content = document.getElementById("detailContent");

  overlay.hidden = false;
  content.innerHTML = `<p class="empty-state">Chargement…</p>`;

  try {
    const article = await api.getArticle(articleId);
    renderArticleDetail(article);
  } catch (err) {
    content.innerHTML = `<p class="empty-state empty-state--error">Erreur : ${escapeHtml(err.message)}</p>`;
  }
}

function renderArticleDetail(article) {
  const content = document.getElementById("detailContent");

  content.innerHTML = `
    <span class="badge" data-sev="${escapeHtml(article.severity || "inconnu")}">${severityLabel(article.severity)}</span>
    <h2 id="detailTitle" class="detail-title">${escapeHtml(article.title)}</h2>
    <p class="detail-source">
      ${article.author ? escapeHtml(article.author) + " · " : ""}${formatDate(article.published_at || article.created_at)}
      · <a href="${escapeHtml(article.url)}" target="_blank" rel="noopener">Voir la source ↗</a>
    </p>

    <p class="detail-summary">${escapeHtml(article.summary_fr || article.summary || "Pas encore de résumé — lance une analyse IA.")}</p>

    <dl class="detail-grid">
      ${article.cvss_score ? `<dt>Score CVSS</dt><dd class="mono">${escapeHtml(article.cvss_score)}</dd>` : ""}
      ${article.cve_ids ? `<dt>CVE</dt><dd class="mono">${escapeHtml(article.cve_ids)}</dd>` : ""}
      ${article.affected_systems ? `<dt>Systèmes affectés</dt><dd>${escapeHtml(article.affected_systems)}</dd>` : ""}
      ${article.affected_companies ? `<dt>Entreprises affectées</dt><dd>${escapeHtml(article.affected_companies)}</dd>` : ""}
      ${article.protection_advice ? `<dt>Conseils de protection</dt><dd>${escapeHtml(article.protection_advice)}</dd>` : ""}
    </dl>

    <button class="btn btn-primary" id="analyzeBtn">
      ${article.ai_processed ? "Relancer l'analyse IA" : "Analyser avec l'IA"}
    </button>
  `;

  document.getElementById("analyzeBtn").addEventListener("click", async (e) => {
    e.target.disabled = true;
    e.target.textContent = "Analyse en cours…";
    try {
      await api.summarizeArticle(article.id);
      const updated = await api.getArticle(article.id);
      renderArticleDetail(updated);
    } catch (err) {
      e.target.disabled = false;
      e.target.textContent = "Réessayer l'analyse IA";
      alert(`Échec de l'analyse : ${err.message}`);
    }
  });
}

function closeDetail() {
  document.getElementById("detailOverlay").hidden = true;
}

// --- Sources ---

async function loadSources() {
  const list = document.getElementById("sourceList");
  list.innerHTML = `<li class="empty-state">Chargement…</li>`;

  try {
    const sources = await api.getSources();
    list.innerHTML = "";

    if (sources.length === 0) {
      list.innerHTML = `<li class="empty-state">Aucune source configurée.</li>`;
      return;
    }

    sources.forEach((source) => list.appendChild(renderSourceItem(source)));
  } catch (err) {
    list.innerHTML = `<li class="empty-state empty-state--error">Erreur : ${escapeHtml(err.message)}</li>`;
  }
}

function renderSourceItem(source) {
  const item = document.createElement("li");
  item.className = "source-item";

  item.innerHTML = `
    <div class="source-info">
      <span class="source-status ${source.is_active ? "is-active" : ""}"></span>
      <div>
        <p class="source-name">${escapeHtml(source.name)}</p>
        <p class="source-url mono">${escapeHtml(source.url)}</p>
      </div>
    </div>
    <div class="source-actions">
      <button class="icon-btn" data-action="toggle" title="Activer / désactiver">${source.is_active ? "⏸" : "▶"}</button>
      <button class="icon-btn icon-btn--danger" data-action="delete" title="Supprimer">🗑</button>
    </div>
  `;

  item.querySelector('[data-action="toggle"]').addEventListener("click", async () => {
    try {
      await api.toggleSource(source.id);
      loadSources();
      loadDashboard();
    } catch (err) {
      alert(`Erreur : ${err.message}`);
    }
  });

  item.querySelector('[data-action="delete"]').addEventListener("click", async () => {
    if (!confirm(`Supprimer la source "${source.name}" ?`)) return;
    try {
      await api.deleteSource(source.id);
      loadSources();
      loadDashboard();
    } catch (err) {
      alert(`Erreur : ${err.message}`);
    }
  });

  return item;
}

// --- Événements globaux ---

function setupEventListeners() {
  document.getElementById("refreshBtn").addEventListener("click", async (e) => {
    e.target.disabled = true;
    e.target.textContent = "Collecte en cours…";
    try {
      const result = await api.triggerRefresh();
      await loadDashboard();
      await loadArticles();
      alert(`Collecte terminée : ${result.new_articles} nouvel(les) article(s) sur ${result.sources_checked} source(s).`);
    } catch (err) {
      alert(`Erreur pendant la collecte : ${err.message}`);
    } finally {
      e.target.disabled = false;
      e.target.textContent = "Lancer une collecte";
    }
  });

  document.getElementById("filterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    state.filters = {
      q: document.getElementById("fSearch").value.trim(),
      cve: document.getElementById("fCve").value.trim(),
      severity: document.getElementById("fSeverity").value,
      category_id: document.getElementById("fCategory").value,
    };
    loadArticles();
  });

  document.getElementById("loadMoreBtn").addEventListener("click", () => loadArticles({ append: true }));

  document.getElementById("sourceForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("sName").value.trim();
    const url = document.getElementById("sUrl").value.trim();

    try {
      await api.createSource({ name, url });
      e.target.reset();
      loadSources();
    } catch (err) {
      alert(`Erreur : ${err.message}`);
    }
  });

  document.getElementById("detailClose").addEventListener("click", closeDetail);
  document.getElementById("detailOverlay").addEventListener("click", (e) => {
    if (e.target.id === "detailOverlay") closeDetail();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeDetail();
  });
}

// --- Démarrage ---

function init() {
  setupEventListeners();
  loadDashboard();
  loadCategories();
  loadArticles();
  loadSources();
}

document.addEventListener("DOMContentLoaded", init);
