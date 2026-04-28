// Customer Review Dashboard — frontend logic

let currentPage = 1;
const PLOTLY_CONFIG = { responsive: true, displayModeBar: false };

// --- Helpers ---
function show(id) { document.getElementById(id).classList.remove("hidden"); }
function hide(id) { document.getElementById(id).classList.add("hidden"); }

function getFilters() {
  return {
    start_date: document.getElementById("start-date").value,
    end_date:   document.getElementById("end-date").value,
    category:   document.getElementById("category-filter").value,
    brand:      document.getElementById("brand-filter").value,
    product:    document.getElementById("product-filter").value,
  };
}

function buildQuery(extra = {}) {
  const params = { ...getFilters(), ...extra };
  return "?" + new URLSearchParams(
    Object.fromEntries(Object.entries(params).filter(([, v]) => v !== ""))
  ).toString();
}

function starRating(n) {
  const full = Math.round(n);
  return "★".repeat(full) + "☆".repeat(5 - full);
}

// --- Auth ---
document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const username = document.getElementById("username").value;
  const password = document.getElementById("password").value;
  const res = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (res.ok) {
    hide("login-page");
    show("dashboard-page");
    document.getElementById("seller-label").textContent = username;
    await loadFilterOptions();
    await refreshDashboard();
  } else {
    document.getElementById("login-error").classList.remove("hidden");
  }
});

document.getElementById("logout-btn").addEventListener("click", async () => {
  await fetch("/api/logout", { method: "POST" });
  hide("dashboard-page");
  show("login-page");
});

// --- Filters ---
async function loadFilterOptions() {
  const res = await fetch("/api/filters/options");
  if (!res.ok) return;
  const data = await res.json();

  const catSel = document.getElementById("category-filter");
  catSel.innerHTML = '<option value="">All Categories</option>';
  data.categories.forEach(c => catSel.append(new Option(c, c)));

  await updateBrandOptions();
}

async function updateBrandOptions() {
  const category = document.getElementById("category-filter").value;
  const params = new URLSearchParams();
  if (category) params.set("category", category);

  const res = await fetch("/api/filters/options?" + params.toString());
  if (!res.ok) return;
  const data = await res.json();

  const brandSel = document.getElementById("brand-filter");
  const prevBrand = brandSel.value;
  brandSel.innerHTML = '<option value="">All Brands</option>';
  data.brands.forEach(b => brandSel.append(new Option(b, b)));
  // restore previous selection if still valid
  if (data.brands.includes(prevBrand)) brandSel.value = prevBrand;

  await updateProductOptions();
}

async function updateProductOptions() {
  const category = document.getElementById("category-filter").value;
  const brand = document.getElementById("brand-filter").value;
  const params = new URLSearchParams();
  if (category) params.set("category", category);
  if (brand) params.set("brand", brand);

  const res = await fetch("/api/filters/options?" + params.toString());
  if (!res.ok) return;
  const data = await res.json();

  const prodSel = document.getElementById("product-filter");
  const prevProd = prodSel.value;
  prodSel.innerHTML = '<option value="">All Products</option>';
  data.products.forEach(p => prodSel.append(new Option(p.name || p, p.asin || p)));
  // restore previous selection if still valid
  const validAsins = data.products.map(p => p.asin || p);
  if (validAsins.includes(prevProd)) prodSel.value = prevProd;
}

// Cascading change listeners
document.getElementById("category-filter").addEventListener("change", async () => {
  // reset brand and product when category changes
  document.getElementById("brand-filter").innerHTML = '<option value="">All Brands</option>';
  document.getElementById("product-filter").innerHTML = '<option value="">All Products</option>';
  await updateBrandOptions();
  currentPage = 1;
  refreshDashboard();
});

document.getElementById("brand-filter").addEventListener("change", async () => {
  // reset product when brand changes
  document.getElementById("product-filter").innerHTML = '<option value="">All Products</option>';
  await updateProductOptions();
  currentPage = 1;
  refreshDashboard();
});

document.getElementById("product-filter").addEventListener("change", () => {
  currentPage = 1;
  refreshDashboard();
});

["start-date", "end-date"].forEach(id => {
  document.getElementById(id).addEventListener("change", () => {
    currentPage = 1;
    refreshDashboard();
  });
});

// --- Dashboard refresh ---
async function refreshDashboard() {
  show("loading-indicator");
  await Promise.all([
    loadKPIsAndSentiment(),
    loadKeywordsCharts(),
    loadRootCauses(),
    loadReviewsTable(),
  ]);
  hide("loading-indicator");
}

// --- KPIs + Sentiment chart ---
async function loadKPIsAndSentiment() {
  const res = await fetch("/api/sentiment-distribution" + buildQuery());
  if (!res.ok) return;
  const d = await res.json();

  document.getElementById("kpi-total").textContent    = d.total.toLocaleString();
  document.getElementById("kpi-positive").textContent = d.positive.toLocaleString();
  document.getElementById("kpi-neutral").textContent  = d.neutral.toLocaleString();
  document.getElementById("kpi-negative").textContent = d.negative.toLocaleString();

  const total = d.total || 1;
  const pct = v => ((v / total) * 100).toFixed(1) + "%";

  Plotly.newPlot("sentiment-chart", [
    {
      type: "pie",
      labels: [`Positive (${pct(d.positive)})`, `Neutral (${pct(d.neutral)})`, `Negative (${pct(d.negative)})`],
      values: [d.positive, d.neutral, d.negative],
      hole: 0.55,
      marker: {
        colors: ["#4caf50", "#ff9800", "#f44336"],
        line: { color: "#fff", width: 2 }
      },
      textinfo: "percent",
      hoverinfo: "label+value",
    }
  ], {
    margin: { t: 10, b: 10, l: 10, r: 10 },
    height: 260,
    showlegend: true,
    legend: { orientation: "h", y: -0.15 },
    paper_bgcolor: "transparent",
    plot_bgcolor: "transparent",
    annotations: [{
      text: `<b>${d.total}</b><br>Reviews`,
      x: 0.5, y: 0.5,
      font: { size: 14, color: "#333" },
      showarrow: false
    }]
  }, PLOTLY_CONFIG);
}

// --- Keywords charts ---
async function loadKeywordsCharts() {
  const res = await fetch("/api/top-keywords" + buildQuery());
  if (!res.ok) return;
  const data = await res.json();

  const aspects = Object.keys(data.positive || {});
  const posValues = aspects.map(a => data.positive[a]);
  const negValues = aspects.map(a => data.negative[a]);

  const layout = (title) => ({
    margin: { t: 30, b: 60, l: 20, r: 20 },
    height: 280,
    title: { text: title, font: { size: 13 } },
    xaxis: { tickangle: -15, automargin: true },
    yaxis: { title: "Reviews", showgrid: true, gridcolor: "#f0f0f0" },
    paper_bgcolor: "transparent",
    plot_bgcolor: "transparent",
    font: { size: 11 },
    bargap: 0.3,
  });

  Plotly.newPlot("keywords-positive-chart", [{
    type: "bar",
    x: aspects,
    y: posValues,
    text: posValues.map(v => v.toString()),
    textposition: "auto",
    marker: { color: ["#4caf50","#66bb6a","#81c784","#a5d6a7"], opacity: 0.9 },
    hovertemplate: "<b>%{x}</b><br>%{y} positive reviews<extra></extra>",
  }], layout("💪 Strengths by Aspect"), PLOTLY_CONFIG);

  Plotly.newPlot("keywords-negative-chart", [{
    type: "bar",
    x: aspects,
    y: negValues,
    text: negValues.map(v => v.toString()),
    textposition: "auto",
    marker: { color: ["#f44336","#ef5350","#e57373","#ef9a9a"], opacity: 0.9 },
    hovertemplate: "<b>%{x}</b><br>%{y} negative reviews<extra></extra>",
  }], layout("⚠️ Issues by Aspect"), PLOTLY_CONFIG);
}

// --- Root Causes & Suggestions ---
async function loadRootCauses() {
  const res = await fetch("/api/root-causes" + buildQuery());
  if (!res.ok) return;
  const data = await res.json();

  document.getElementById("root-causes-count").textContent =
    `${data.total_negative} negative reviews analyzed`;

  const body = document.getElementById("root-causes-body");
  if (!data.aspects || data.aspects.length === 0) {
    body.innerHTML = `<p style="color:#aaa;padding:1rem">No negative reviews found for selected filters.</p>`;
    return;
  }

  const grid = document.createElement("div");
  grid.className = "rc-grid";

  data.aspects.forEach(asp => {
    const card = document.createElement("div");
    card.className = `rc-card severity-${asp.severity}`;
    card.innerHTML = `
      <div class="rc-header">
        <div class="rc-title">${asp.icon} ${asp.label}</div>
        <span class="rc-badge ${asp.severity}">${asp.severity.toUpperCase()} · ${asp.percentage}%</span>
      </div>
      <div class="rc-count">${asp.count} negative reviews in this category</div>
      <div class="rc-section-title">Root Causes</div>
      <ul class="rc-list causes">
        ${asp.root_causes.map(c => `<li>${c}</li>`).join("")}
      </ul>
      <div class="rc-section-title" style="margin-top:0.75rem">Suggestions</div>
      <ul class="rc-list suggestions">
        ${asp.suggestions.map(s => `<li>${s}</li>`).join("")}
      </ul>
    `;
    grid.appendChild(card);
  });

  body.innerHTML = "";
  body.appendChild(grid);
}

// --- Reviews table ---
async function loadReviewsTable() {
  const res = await fetch("/api/sample-reviews" + buildQuery({ page: currentPage }));
  if (!res.ok) return;
  const data = await res.json();

  const tbody = document.querySelector("#reviews-table tbody");
  tbody.innerHTML = "";

  if (data.reviews.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:#aaa;padding:2rem">No reviews found for selected filters.</td></tr>`;
  } else {
    data.reviews.forEach(r => {
      const badgeClass = `badge-${r.sentiment}`;
      const pct = (r.probability * 100).toFixed(0);
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td title="${r.text}">${r.text}</td>
        <td><span class="stars">${starRating(r.rating)}</span></td>
        <td><span class="badge ${badgeClass}">${r.sentiment}</span></td>
        <td>
          <div class="confidence-bar">
            <div class="bar-bg"><div class="bar-fill" style="width:${pct}%"></div></div>
            <span style="font-size:0.75rem;color:#888;white-space:nowrap">${pct}%</span>
          </div>
        </td>
        <td style="font-size:0.8rem;color:#888">${r.asin}</td>
        <td style="font-size:0.8rem;color:#888;white-space:nowrap">${r.date}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  document.getElementById("table-count").textContent = `${data.total.toLocaleString()} reviews`;
  document.getElementById("page-info").textContent = `Page ${currentPage} of ${Math.max(1, Math.ceil(data.total / 10))}`;
  document.getElementById("prev-page").disabled = currentPage <= 1;
  document.getElementById("next-page").disabled = (currentPage * 10) >= data.total;
}

document.getElementById("prev-page").addEventListener("click", () => {
  if (currentPage > 1) { currentPage--; loadReviewsTable(); }
});
document.getElementById("next-page").addEventListener("click", () => {
  currentPage++; loadReviewsTable();
});
