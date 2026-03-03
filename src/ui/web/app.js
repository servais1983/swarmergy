/**
 * Swarmergy Web App - Client JavaScript
 * Gère l'authentification, le tableau de bord et les données en temps réel.
 */

const API_BASE = (window.SWARMERGY_API_URL || "http://localhost:3000") + "/api/v1";

// ──────────────────────────────────────────────
// Utilitaires
// ──────────────────────────────────────────────

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function getToken() {
  return localStorage.getItem("swarmergy_token");
}

function setToken(token) {
  localStorage.setItem("swarmergy_token", token);
}

function clearToken() {
  localStorage.removeItem("swarmergy_token");
  localStorage.removeItem("swarmergy_user");
}

function getUser() {
  try {
    return JSON.parse(localStorage.getItem("swarmergy_user") || "null");
  } catch {
    return null;
  }
}

async function apiFetch(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw Object.assign(new Error(data.error || "Erreur réseau"), {
      status: res.status,
      code: data.code,
    });
  }
  return data;
}

function formatDate(iso) {
  if (!iso) return "--";
  return new Date(iso).toLocaleString("fr-BE", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatKw(val) {
  if (val === undefined || val === null) return "-- kW";
  return `${Number(val).toFixed(2)} kW`;
}

// ──────────────────────────────────────────────
// Authentification
// ──────────────────────────────────────────────

function initLoginPage() {
  const form = $("#loginForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = $("#loginError");
    const btnText = $(".btn-text", form);
    const spinner = $(".spinner", form);

    errEl.classList.add("hidden");
    btnText.classList.add("hidden");
    spinner.classList.remove("hidden");

    try {
      const { token, user } = await apiFetch("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: $("#email").value.trim(),
          password: $("#password").value,
        }),
      });
      setToken(token);
      localStorage.setItem("swarmergy_user", JSON.stringify(user));
      window.location.href = "dashboard.html";
    } catch (err) {
      errEl.textContent = err.message || "Identifiants incorrects";
      errEl.classList.remove("hidden");
    } finally {
      btnText.classList.remove("hidden");
      spinner.classList.add("hidden");
    }
  });
}

// ──────────────────────────────────────────────
// Dashboard
// ──────────────────────────────────────────────

let _refreshInterval = null;

function initDashboard() {
  const user = getUser();
  if (!user) {
    window.location.href = "index.html";
    return;
  }

  const emailEl = $("#userEmail");
  if (emailEl) emailEl.textContent = user.email;

  const logoutBtn = $("#logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearToken();
      window.location.href = "index.html";
    });
  }

  // Chargement initial
  loadAlveoles();
  loadTransactions();

  // Rafraîchissement toutes les 30s
  _refreshInterval = setInterval(() => {
    loadAlveoles();
    loadTransactions();
  }, 30_000);
}

async function loadAlveoles() {
  try {
    const { data: alveoles } = await apiFetch("/alveoles?limit=20");
    renderKpis(alveoles);
    renderAlveoles(alveoles);

    if (alveoles.length > 0) {
      const rucheId = alveoles[0].ruche_id;
      loadRucheStats(rucheId);
    }
  } catch (err) {
    if (err.status === 401) {
      clearToken();
      window.location.href = "index.html";
    }
    console.error("Erreur chargement alvéoles:", err);
  }
}

function renderKpis(alveoles) {
  const online = alveoles.filter((a) => a.status === "online");
  const totalProd = online.reduce((s, a) => s + (a.last_reading?.production_kw || 0), 0);
  const totalConso = online.reduce((s, a) => s + (a.last_reading?.consumption_kw || 0), 0);
  const avgBatt = online.length
    ? online.reduce((s, a) => s + (a.last_reading?.battery_level || 0), 0) / online.length
    : 0;
  const totalNrg = alveoles.reduce((s, a) => s + (a.nrg_balance || 0), 0);

  setInnerText("#kpiProduction", formatKw(totalProd));
  setInnerText("#kpiConsumption", formatKw(totalConso));
  setInnerText("#kpiBattery", `${Math.round(avgBatt * 100)}%`);
  setInnerText("#kpiNrg", `${totalNrg.toFixed(2)} NRG`);

  const fill = $("#batteryFill");
  if (fill) fill.style.width = `${Math.round(avgBatt * 100)}%`;
}

function renderAlveoles(alveoles) {
  const grid = $("#alveoleGrid");
  if (!grid) return;

  if (!alveoles.length) {
    grid.innerHTML = '<div class="empty-state">Aucune alvéole enregistrée</div>';
    return;
  }

  grid.innerHTML = alveoles.map((a) => {
    const r = a.last_reading || {};
    const statusClass = `status-${a.status}`;
    const statusLabel = { online: "En ligne", offline: "Hors ligne", maintenance: "Maintenance" }[a.status] || a.status;

    return `
      <div class="alveole-card">
        <div class="alveole-header">
          <span class="alveole-id">${escapeHtml(a.alveole_id)}</span>
          <span class="status-badge ${statusClass}">${statusLabel}</span>
        </div>
        <div class="alveole-metrics">
          <div class="alveole-metric">
            <span class="metric-val">${r.production_kw !== undefined ? r.production_kw.toFixed(2) : "--"} kW</span>
            <span class="metric-lbl">☀️ Production</span>
          </div>
          <div class="alveole-metric">
            <span class="metric-val">${r.consumption_kw !== undefined ? r.consumption_kw.toFixed(2) : "--"} kW</span>
            <span class="metric-lbl">⚡ Consommation</span>
          </div>
          <div class="alveole-metric">
            <span class="metric-val">${r.battery_level !== undefined ? Math.round(r.battery_level * 100) : "--"}%</span>
            <span class="metric-lbl">🔋 Batterie</span>
          </div>
          <div class="alveole-metric">
            <span class="metric-val">${r.grid_kw !== undefined ? (r.grid_kw >= 0 ? "+" : "") + r.grid_kw.toFixed(2) : "--"} kW</span>
            <span class="metric-lbl">🔌 Réseau</span>
          </div>
        </div>
      </div>`;
  }).join("");
}

async function loadRucheStats(rucheId) {
  try {
    const stats = await apiFetch(`/energy/stats/${encodeURIComponent(rucheId)}`);
    setInnerText("#rucheOnline", `${stats.alveoles?.online || 0} / ${stats.alveoles?.total || 0}`);
    setInnerText("#rucheSufficiency", `${Math.round((stats.self_sufficiency || 0) * 100)}%`);
    const balance = stats.net_balance_kw || 0;
    const balanceEl = $("#rucheBalance");
    if (balanceEl) {
      balanceEl.textContent = `${balance >= 0 ? "+" : ""}${balance.toFixed(2)} kW`;
      balanceEl.style.color = balance >= 0 ? "var(--color-leaf)" : "var(--color-error)";
    }
    setInnerText("#rucheTrades", `${(stats.transactions_24h?.total_kwh || 0).toFixed(1)} kWh`);
  } catch (err) {
    console.error("Erreur stats ruche:", err);
  }
}

async function loadTransactions() {
  try {
    const { data: txs } = await apiFetch("/energy/transactions?limit=10");
    renderTransactions(txs);
  } catch (err) {
    console.error("Erreur transactions:", err);
  }
}

function renderTransactions(txs) {
  const tbody = $("#transactionsBody");
  if (!tbody) return;

  if (!txs.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-state">Aucune transaction récente</td></tr>';
    return;
  }

  tbody.innerHTML = txs.map((tx) => {
    const statusClass = `tx-status-${tx.status}`;
    const statusLabel = { confirmed: "Confirmée", pending: "En attente", rejected: "Rejetée", cancelled: "Annulée" }[tx.status] || tx.status;
    return `
      <tr>
        <td>${formatDate(tx.timestamp)}</td>
        <td><code>${escapeHtml(tx.from_alveole)}</code></td>
        <td><code>${escapeHtml(tx.to_alveole)}</code></td>
        <td>${tx.energy_kwh.toFixed(3)}</td>
        <td>${tx.nrg_amount.toFixed(4)}</td>
        <td><span class="tx-status ${statusClass}">${statusLabel}</span></td>
      </tr>`;
  }).join("");
}

function setInnerText(selector, text) {
  const el = $(selector);
  if (el) el.textContent = text;
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ──────────────────────────────────────────────
// Routage et initialisation
// ──────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  const path = window.location.pathname;

  if (path.endsWith("dashboard.html")) {
    initDashboard();
  } else {
    initLoginPage();
  }
});

// Nettoyage à la fermeture
window.addEventListener("beforeunload", () => {
  if (_refreshInterval) clearInterval(_refreshInterval);
});
