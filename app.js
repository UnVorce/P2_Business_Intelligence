const CP = {
  yellow: "#E2C275",   // Constellation Gold
  cyan: "#38BDF8",     // System Window Azure
  magenta: "#818CF8",  // Nebula Indigo
  purple: "#6366F1",   // Deep Starlight Indigo
  green: "#5EEAD4",    // Ethereal Teal
  orange: "#CBD5E1",   // Silver Mist
  palette: ["#38BDF8", "#E2C275", "#818CF8", "#5EEAD4", "#CBD5E1", "#F472B6"],
};

let DATA = null;
const state = {
  page: "overview",
  dateStart: "",
  dateEnd: "",
  stores: new Set(),
  categories: new Set(),
  metricMode: "rev",
  avfModels: new Set(),
  subFcMode: "store",
};

function fmtUSD(v) {
  return "$" + Number(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
function fmtInt(v) {
  return Math.round(Number(v)).toLocaleString("en-US");
}

function cyberLayout(title, xTitle = "", yTitle = "") {
  return {
    title: { text: title, font: { family: "Cinzel, serif", size: 15, color: "#E2C275" } },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(6, 9, 19, 0.60)",
    font: { family: "Inter, sans-serif", color: "#E2E8F0", size: 12 },
    xaxis: { title: xTitle, gridcolor: "rgba(56, 189, 248, 0.08)", zerolinecolor: "rgba(56, 189, 248, 0.16)" },
    yaxis: { title: yTitle, gridcolor: "rgba(56, 189, 248, 0.08)", zerolinecolor: "rgba(56, 189, 248, 0.16)" },
    margin: { l: 54, r: 20, t: 46, b: 42 },
    hovermode: "x unified",
    legend: { orientation: "h", y: -0.22 },
  };
}

const PLOT_CFG = { responsive: true, displaylogo: false };

function kpiHTML(label, value, delta = "", deltaClass = "") {
  return `
    <div class="kpi-card">
      <div class="kpi-label">${label}</div>
      <div class="kpi-value">${value}</div>
      ${delta ? `<div class="kpi-delta ${deltaClass}">${delta}</div>` : ""}
    </div>
  `;
}

function renderTable(containerId, columns, rows, bestMatcher = null) {
  const wrap = document.getElementById(containerId);
  let html = "<table><thead><tr>";
  for (const col of columns) html += `<th>${col.label}</th>`;
  html += "</tr></thead><tbody>";
  for (const r of rows) {
    const isBest = bestMatcher && bestMatcher(r);
    html += `<tr class="${isBest ? "best-row" : ""}">`;
    for (const col of columns) {
      const raw = r[col.key];
      const formatted = col.fmt ? col.fmt(raw, r) : raw;
      const badge = isBest && col.badge ? `<span class="badge-best">JUARA</span>` : "";
      html += `<td>${formatted}${badge}</td>`;
    }
    html += "</tr>";
  }
  html += "</tbody></table>";
  wrap.innerHTML = html;
}

function initControls() {
  // Sidebar collapse
  document.getElementById("sidebar-toggle").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("collapsed");
    setTimeout(() => {
      document.querySelectorAll(".js-plotly-plot").forEach((el) => Plotly.Plots.resize(el));
    }, 220);
  });

  // Page switching
  const switchPage = (target) => {
    state.page = target;
    document.querySelectorAll(".nav-item, .mobile-nav-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.page === target);
    });
    document.getElementById("page-overview").classList.toggle("active", target === "overview");
    document.getElementById("page-analytics").classList.toggle("active", target === "analytics");
    document.getElementById("page-inventory").classList.toggle("active", target === "inventory");
    document.getElementById("sidebar-filters").style.display = target === "overview" ? "block" : "none";
    if (target === "overview") renderPage1();
    else if (target === "analytics") renderPage2();
    else renderPage3();
    setTimeout(() => {
      document.querySelectorAll(".js-plotly-plot").forEach((el) => Plotly.Plots.resize(el));
    }, 50);
  };

  document.querySelectorAll(".nav-item, .mobile-nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchPage(btn.dataset.page));
  });

  // Date inputs
  const ds = document.getElementById("date-start");
  const de = document.getElementById("date-end");
  ds.min = DATA.meta.date_min; ds.max = DATA.meta.date_max; ds.value = DATA.meta.date_min;
  de.min = DATA.meta.date_min; de.max = DATA.meta.date_max; de.value = DATA.meta.date_max;
  state.dateStart = DATA.meta.date_min;
  state.dateEnd = DATA.meta.date_max;

  const onDateChange = () => {
    state.dateStart = ds.value || DATA.meta.date_min;
    state.dateEnd = de.value || DATA.meta.date_max;
    renderPage1();
  };
  ds.addEventListener("change", onDateChange);
  de.addEventListener("change", onDateChange);

  // Store & Category chips
  DATA.meta.stores.forEach((s) => state.stores.add(s));
  DATA.meta.categories.forEach((c) => state.categories.add(c));

  const renderChips = (containerId, items, setRef, cls = "") => {
    const el = document.getElementById(containerId);
    el.innerHTML = "";
    items.forEach((item) => {
      const btn = document.createElement("button");
      btn.className = `chip ${cls} ${setRef.has(item) ? "active" : ""}`;
      btn.textContent = item;
      btn.addEventListener("click", () => {
        if (setRef.has(item) && setRef.size > 1) setRef.delete(item);
        else setRef.add(item);
        renderChips(containerId, items, setRef, cls);
        renderPage1();
      });
      el.appendChild(btn);
    });
  };

  renderChips("store-chips", DATA.meta.stores, state.stores);
  renderChips("cat-chips", DATA.meta.categories, state.categories, "yellow");

  document.getElementById("reset-stores").addEventListener("click", () => {
    DATA.meta.stores.forEach((s) => state.stores.add(s));
    renderChips("store-chips", DATA.meta.stores, state.stores);
    renderPage1();
  });
  document.getElementById("reset-cats").addEventListener("click", () => {
    DATA.meta.categories.forEach((c) => state.categories.add(c));
    renderChips("cat-chips", DATA.meta.categories, state.categories, "yellow");
    renderPage1();
  });

  // Page 2 toggles
  document.querySelectorAll("#metric-mode-toggle .seg-btn").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll("#metric-mode-toggle .seg-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.metricMode = b.dataset.mode;
      renderModelTable();
    });
  });

  document.querySelectorAll("#subfc-toggle .seg-btn").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll("#subfc-toggle .seg-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.subFcMode = b.dataset.sub;
      renderSubForecast();
    });
  });

  // AvF model chips
  const bestModel = DATA.metrics_rev[0].Model;
  state.avfModels.add(bestModel);
  state.avfModels.add("Seasonal Naive (7d)");
  const allModels = Object.keys(DATA.test_comp[0]).filter((k) => k !== "date" && k !== "actual");
  const avfContainer = document.getElementById("avf-model-chips");
  const drawAvfChips = () => {
    avfContainer.innerHTML = "";
    allModels.forEach((m) => {
      const btn = document.createElement("button");
      btn.className = `chip ${state.avfModels.has(m) ? "active" : ""}`;
      btn.textContent = m;
      btn.addEventListener("click", () => {
        if (state.avfModels.has(m)) state.avfModels.delete(m);
        else state.avfModels.add(m);
        drawAvfChips();
        renderAvfChart();
      });
      avfContainer.appendChild(btn);
    });
  };
  drawAvfChips();

  // Simulator controls
  document.getElementById("sim-lt").addEventListener("input", renderSimulator);
  document.getElementById("sim-sl").addEventListener("change", renderSimulator);
  document.getElementById("export-reorder-btn").addEventListener("click", exportReorderCSV);
}

function renderPage1() {
  const rows = DATA.daily_cube.filter(
    (r) =>
      r.transaction_date >= state.dateStart &&
      r.transaction_date <= state.dateEnd &&
      state.stores.has(r.store_location) &&
      state.categories.has(r.product_category)
  );

  let totalRev = 0, totalQty = 0, totalOrders = 0;
  const byDate = {}, byMonth = {}, byStore = {}, byCat = {};
  for (const r of rows) {
    totalRev += r.revenue;
    totalQty += r.qty;
    totalOrders += r.orders;
    byDate[r.transaction_date] = (byDate[r.transaction_date] || 0) + r.revenue;
    const ym = r.transaction_date.slice(0, 7);
    byMonth[ym] = (byMonth[ym] || 0) + r.revenue;
    byStore[r.store_location] = (byStore[r.store_location] || 0) + r.revenue;
    byCat[r.product_category] = (byCat[r.product_category] || 0) + r.revenue;
  }

  const dates = Object.keys(byDate).sort();
  const nDays = Math.max(1, dates.length);
  const aov = totalOrders > 0 ? totalRev / totalOrders : 0;

  document.getElementById("p1-kpis").innerHTML =
    kpiHTML("Total Revenue", fmtUSD(totalRev), `Avg ${fmtUSD(totalRev / nDays)}/hari`) +
    kpiHTML("Total Transaksi", fmtInt(totalOrders), `${fmtInt(totalOrders / nDays)} order/hari`, "yellow") +
    kpiHTML("Total Item Terjual", fmtInt(totalQty), `${fmtInt(totalQty / nDays)} unit/hari`) +
    kpiHTML("Average Order Value", fmtUSD(aov), `${nDays} hari aktif`, "magenta");

  // 1. Daily trend + 7d MA
  const revVals = dates.map((d) => byDate[d]);
  const ma7 = revVals.map((_, i) => {
    if (i < 6) return null;
    let s = 0;
    for (let j = i - 6; j <= i; j++) s += revVals[j];
    return +(s / 7).toFixed(2);
  });

  Plotly.newPlot("chart-daily-trend", [
    { x: dates, y: revVals, type: "scatter", mode: "lines", name: "Daily Revenue", line: { color: "rgba(56, 189, 248, 0.45)", width: 1.5 }, fill: "tozeroy", fillcolor: "rgba(56, 189, 248, 0.07)" },
    { x: dates, y: ma7, type: "scatter", mode: "lines", name: "7-Day Moving Avg", line: { color: CP.yellow, width: 2.6 } },
  ], cyberLayout("Tren Revenue Harian & Moving Average 7-Hari", "Tanggal", "Revenue ($)"), PLOT_CFG);

  // 2. Monthly bar
  const months = Object.keys(byMonth).sort();
  const mVals = months.map((m) => byMonth[m]);
  Plotly.newPlot("chart-monthly", [
    { x: months, y: mVals, type: "bar", marker: { color: mVals, colorscale: [[0, "#1E293B"], [0.5, CP.cyan], [1, CP.yellow]] }, text: mVals.map((v) => "$" + (v / 1000).toFixed(1) + "k"), textposition: "outside" },
  ], { ...cyberLayout("Total Revenue per Bulan", "Bulan", "Revenue ($)"), showlegend: false }, PLOT_CFG);

  // 3. Store bar
  const storeEntries = Object.entries(byStore).sort((a, b) => a[1] - b[1]);
  Plotly.newPlot("chart-store", [
    { x: storeEntries.map((e) => e[1]), y: storeEntries.map((e) => e[0]), type: "bar", orientation: "h", marker: { color: CP.cyan }, text: storeEntries.map((e) => "$" + (e[1] / 1000).toFixed(1) + "k"), textposition: "auto" },
  ], { ...cyberLayout("Revenue per Lokasi Toko", "Revenue ($)"), showlegend: false, margin: { l: 120, r: 20, t: 46, b: 40 } }, PLOT_CFG);

  // 4. Category bar
  const catEntries = Object.entries(byCat).sort((a, b) => a[1] - b[1]);
  Plotly.newPlot("chart-category", [
    { x: catEntries.map((e) => e[1]), y: catEntries.map((e) => e[0]), type: "bar", orientation: "h", marker: { color: CP.magenta }, text: catEntries.map((e) => "$" + (e[1] / 1000).toFixed(1) + "k"), textposition: "auto" },
  ], { ...cyberLayout("Revenue per Kategori Produk", "Revenue ($)"), showlegend: false, margin: { l: 140, r: 20, t: 46, b: 40 } }, PLOT_CFG);

  // 5. Hourly & Heatmap
  const hFiltered = DATA.hourly_cube.filter((r) => state.stores.has(r.store_location) && state.categories.has(r.product_category));
  const byHour = {};
  const dayOrder = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
  const heatMap = {};
  dayOrder.forEach((d) => (heatMap[d] = {}));
  const hoursSet = new Set();

  for (const r of hFiltered) {
    byHour[r.hour] = (byHour[r.hour] || 0) + r.qty;
    hoursSet.add(r.hour);
    if (heatMap[r.day_name]) heatMap[r.day_name][r.hour] = (heatMap[r.day_name][r.hour] || 0) + r.qty;
  }
  const hours = Array.from(hoursSet).sort((a, b) => a - b);
  Plotly.newPlot("chart-hourly", [
    { x: hours, y: hours.map((h) => byHour[h] || 0), type: "scatter", mode: "lines", fill: "tozeroy", line: { color: CP.green, width: 2.4 }, fillcolor: "rgba(94, 234, 212, 0.12)" },
  ], { ...cyberLayout("Pola Jam Sibuk (Qty/Jam)", "Jam", "Qty Terjual"), showlegend: false }, PLOT_CFG);

  const zHeat = dayOrder.map((d) => hours.map((h) => heatMap[d][h] || 0));
  Plotly.newPlot("chart-heatmap", [
    { x: hours, y: dayOrder, z: zHeat, type: "heatmap", colorscale: [[0, "#060913"], [0.4, "#1E3A5F"], [0.75, CP.cyan], [1, CP.yellow]] },
  ], { ...cyberLayout("Heatmap Intensitas Transaksi (Hari × Jam)", "Jam Operasional", ""), margin: { l: 95, r: 20, t: 46, b: 42 } }, PLOT_CFG);

  // 6. Top 10 product types
  const pFiltered = DATA.product_cube.filter((r) => state.stores.has(r.store_location) && state.categories.has(r.product_category));
  const byProd = {};
  for (const r of pFiltered) byProd[r.product_type] = (byProd[r.product_type] || 0) + r.revenue;
  const top10 = Object.entries(byProd).sort((a, b) => b[1] - a[1]).slice(0, 10).reverse();
  Plotly.newPlot("chart-top-products", [
    { x: top10.map((e) => e[1]), y: top10.map((e) => e[0]), type: "bar", orientation: "h", marker: { color: top10.map((e) => e[1]), colorscale: [[0, "#1E293B"], [0.55, CP.magenta], [1, CP.cyan]] }, text: top10.map((e) => "$" + (e[1] / 1000).toFixed(1) + "k"), textposition: "auto" },
  ], { ...cyberLayout("Top 10 Tipe Produk (Berdasarkan Revenue)", "Revenue ($)"), showlegend: false, margin: { l: 170, r: 20, t: 46, b: 40 } }, PLOT_CFG);
}

function renderModelTable() {
  const rows = state.metricMode === "rev" ? DATA.metrics_rev : DATA.metrics_qty;
  const best = rows[0].Model;
  const unit = state.metricMode === "rev" ? "$" : "unit";
  renderTable("model-table-wrap", [
    { key: "Model", label: "Model", badge: true },
    { key: "MAE", label: `MAE (${unit})`, fmt: (v) => Number(v).toFixed(2) },
    { key: "RMSE", label: `RMSE (${unit})`, fmt: (v) => Number(v).toFixed(2) },
    { key: "WAPE_pct", label: "Test WAPE (%)", fmt: (v) => `${Number(v).toFixed(2)}%` },
    { key: "CV_WAPE_pct", label: "CV WAPE (%)", fmt: (v) => `${Number(v).toFixed(2)}%` },
  ], rows, (r) => r.Model === best);
}

function renderAvfChart() {
  const dates = DATA.test_comp.map((r) => r.date);
  const traces = [
    { x: dates, y: DATA.test_comp.map((r) => r.actual), type: "scatter", mode: "lines+markers", name: "Actual (Juni 2023)", line: { color: "#FFFFFF", width: 2.8 }, marker: { color: CP.yellow, size: 5 } },
  ];
  let idx = 0;
  for (const m of state.avfModels) {
    traces.push({
      x: dates,
      y: DATA.test_comp.map((r) => r[m]),
      type: "scatter",
      mode: "lines",
      name: m,
      line: { color: CP.palette[idx % CP.palette.length], width: 2.2, dash: "dash" },
    });
    idx++;
  }
  Plotly.newPlot("chart-avf", traces, cyberLayout("", "Tanggal (Juni 2023)", "Daily Revenue ($)"), PLOT_CFG);
}

function renderSubForecast() {
  if (state.subFcMode === "store") {
    const groups = [...new Set(DATA.forecast_store.map((r) => r.store_location))];
    const traces = groups.map((g, i) => {
      const sub = DATA.forecast_store.filter((r) => r.store_location === g);
      return { x: sub.map((r) => r.date), y: sub.map((r) => r.forecast_total_revenue), type: "scatter", mode: "lines", name: g, line: { color: CP.palette[i], width: 2.5 } };
    });
    Plotly.newPlot("chart-subseries", traces, cyberLayout("Proyeksi Revenue 30 Hari per Lokasi Toko", "Tanggal", "Forecast ($)"), PLOT_CFG);
  } else {
    const groups = [...new Set(DATA.forecast_cat.map((r) => r.product_category))];
    const traces = groups.map((g, i) => {
      const sub = DATA.forecast_cat.filter((r) => r.product_category === g);
      return { x: sub.map((r) => r.date), y: sub.map((r) => r.forecast_total_qty), type: "scatter", mode: "lines", name: g, line: { color: CP.palette[i % CP.palette.length], width: 2.4 } };
    });
    Plotly.newPlot("chart-subseries", traces, cyberLayout("Proyeksi Permintaan 30 Hari per Kategori", "Tanggal", "Forecast (Unit)"), PLOT_CFG);
  }
}

let lastSimRows = [];

function renderSimulator() {
  const lt = parseInt(document.getElementById("sim-lt").value, 10);
  const slSel = document.getElementById("sim-sl");
  const zVal = parseFloat(slSel.value);
  document.getElementById("lt-val").textContent = `${lt} hari`;
  document.getElementById("sl-val").textContent = slSel.options[slSel.selectedIndex].text;

  const baseZ = 1.645;
  const baseLtSqrt = Math.sqrt(2.0);
  const simRows = DATA.cat_reorder.map((r) => {
    const sigma = r.recommended_safety_stock / (baseZ * baseLtSqrt);
    const ss = Math.ceil(zVal * sigma * Math.sqrt(lt));
    const rop = Math.ceil(r.avg_daily_forecast_next30d * lt + ss);
    const scale = rop / Math.max(1, r.recommended_reorder_point_2d_lead);

    const bom = [];
    if (r.rop_2d_lead_biji_kopi_gr !== "") bom.push(`${((r.rop_2d_lead_biji_kopi_gr * scale) / 1000).toFixed(1)} kg kopi`);
    if (r.rop_2d_lead_susu_ml !== "") bom.push(`${((r.rop_2d_lead_susu_ml * scale) / 1000).toFixed(1)} L susu`);
    if (r.rop_2d_lead_teh_sedeng_gr !== "") bom.push(`${((r.rop_2d_lead_teh_sedeng_gr * scale) / 1000).toFixed(1)} kg teh`);
    if (r.rop_2d_lead_kue_pastry_pcs !== "") bom.push(`${Math.ceil(r.rop_2d_lead_kue_pastry_pcs * scale)} pcs pastry`);
    if (r.rop_2d_lead_bubuk_coklat_gr !== "") bom.push(`${((r.rop_2d_lead_bubuk_coklat_gr * scale) / 1000).toFixed(1)} kg coklat`);
    if (r.rop_2d_lead_sirup_perisa_ml !== "") bom.push(`${((r.rop_2d_lead_sirup_perisa_ml * scale) / 1000).toFixed(1)} L sirup`);

    return {
      Kategori: r.product_category,
      ForecastHarian: `${Number(r.avg_daily_forecast_next30d).toFixed(1)} unit`,
      SafetyStock: ss,
      ReorderPoint: rop,
      BomNote: bom.length ? bom.join(" + ") : "-",
    };
  });
  lastSimRows = simRows;

  renderTable("sim-table-wrap", [
    { key: "Kategori", label: "Kategori" },
    { key: "ForecastHarian", label: "Forecast Harian" },
    { key: "SafetyStock", label: "Safety Stock Simulasi" },
    { key: "ReorderPoint", label: "Reorder Point (Porsi)" },
    { key: "BomNote", label: "Estimasi Bahan Baku (BOM)" },
  ], simRows);
}

function exportReorderCSV() {
  if (!lastSimRows.length) return;
  const lt = document.getElementById("sim-lt").value;
  const header = "Kategori,Forecast_Harian,Safety_Stock,Reorder_Point_Porsi,Estimasi_Bahan_Baku_BOM\n";
  const body = lastSimRows
    .map((r) => `"${r.Kategori}","${r.ForecastHarian}",${r.SafetyStock},${r.ReorderPoint},"${r.BomNote}"`)
    .join("\n");
  const blob = new Blob([header + body], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `reorder_plan_lt${lt}d.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

function renderPage2() {
  const best = DATA.metrics_rev[0];
  const next30Rev = DATA.future_rev.reduce((s, r) => s + r.forecast, 0);
  const next30Qty = DATA.future_qty.reduce((s, r) => s + r.forecast, 0);
  const last30Rev = DATA.test_comp.reduce((s, r) => s + r.actual, 0);
  const growth = ((next30Rev - last30Rev) / last30Rev) * 100;

  document.getElementById("p2-kpis").innerHTML =
    kpiHTML("Model Juara (CV-WAPE)", best.Model, `CV-WAPE: ${best.CV_WAPE_pct.toFixed(2)}%`) +
    kpiHTML("Test WAPE (Juni 2023)", `${best.WAPE_pct.toFixed(2)}%`, `MAE: ${fmtUSD(best.MAE)}/hari`, "yellow") +
    kpiHTML("Proyeksi Revenue (Juli)", fmtUSD(next30Rev), `${growth >= 0 ? "+" : ""}${growth.toFixed(1)}% vs Juni`, growth < 0 ? "magenta" : "") +
    kpiHTML("Proyeksi Demand (Juli)", `${fmtInt(next30Qty)} unit`, `Avg ${fmtInt(next30Qty / 30)} unit/hari`, "yellow");

  renderModelTable();
  renderAvfChart();

  // Future 30d forecast with PI
  const hist = DATA.daily_overall.slice(-60);
  const fut = DATA.future_rev;
  const fDates = fut.map((r) => r.date);
  const fRev = fut.map((r) => r.forecast);

  Plotly.newPlot("chart-future-30d", [
    { x: hist.map((r) => r.date), y: hist.map((r) => r.total_revenue), type: "scatter", mode: "lines", name: "Historis (60 Hari)", line: { color: "#94A3B8", width: 2 } },
    { x: [...fDates, ...[...fDates].reverse()], y: [...fut.map((r) => r.upper_95), ...fut.map((r) => r.lower_95).reverse()], fill: "toself", fillcolor: "rgba(129, 140, 248, 0.14)", line: { color: "transparent" }, name: "95% PI" },
    { x: [...fDates, ...[...fDates].reverse()], y: [...fut.map((r) => r.upper_80), ...fut.map((r) => r.lower_80).reverse()], fill: "toself", fillcolor: "rgba(56, 189, 248, 0.22)", line: { color: "transparent" }, name: "80% PI" },
    { x: fDates, y: fRev, type: "scatter", mode: "lines+markers", name: `Forecast (${best.Model})`, line: { color: CP.yellow, width: 2.8 }, marker: { color: CP.cyan, size: 5 } },
  ], cyberLayout("Prediksi Revenue 30 Hari Ke Depan (Juli 2023) — 80% & 95% Prediction Interval", "Tanggal", "Revenue ($)"), PLOT_CFG);

  renderSubForecast();
}

function renderPage3() {
  const best = DATA.metrics_rev[0];
  const next30Rev = DATA.future_rev.reduce((s, r) => s + r.forecast, 0);
  const last30Rev = DATA.test_comp.reduce((s, r) => s + r.actual, 0);
  const growth = ((next30Rev - last30Rev) / last30Rev) * 100;

  renderTable("store-summary-table", [
    { key: "store_location", label: "Lokasi" },
    { key: "best_model", label: "Model" },
    { key: "test_WAPE_pct", label: "WAPE", fmt: (v) => `${v}%` },
    { key: "avg_daily_forecast_next30d", label: "Avg/Hari", fmt: (v) => fmtUSD(v) },
    { key: "total_forecast_30d", label: "Total 30d", fmt: (v) => fmtUSD(v) },
  ], DATA.store_sum);

  renderTable("cat-reorder-table", [
    { key: "product_category", label: "Kategori" },
    { key: "test_WAPE_pct", label: "WAPE", fmt: (v) => `${v}%` },
    { key: "avg_daily_forecast_next30d", label: "Avg/Hari" },
    { key: "recommended_safety_stock", label: "Safety Stock" },
    { key: "recommended_reorder_point_2d_lead", label: "ROP (2d)" },
  ], DATA.cat_reorder);

  renderSimulator();

  document.getElementById("insights-box").innerHTML = `
    <h3>✦ Insight Utama &amp; Rekomendasi Keputusan Bisnis</h3>
    <b>1. Tren Pertumbuhan Konsisten:</b> Revenue harian meningkat kuat dari Januari hingga Juni 2023 dan diproyeksikan mencapai <b>${fmtUSD(next30Rev)}</b> pada Juli 2023 (<b>+${growth.toFixed(1)}%</b> vs Juni).<br>
    <b>2. Model Robust:</b> <b>${best.Model}</b> mencapai stabilitas terbaik (CV-WAPE <b>${best.CV_WAPE_pct.toFixed(2)}%</b>, Test WAPE <b>${best.WAPE_pct.toFixed(2)}%</b>, MAE <b>${fmtUSD(best.MAE)}/hari</b>), jauh mengungguli baseline <i>Seasonal Naive</i>.<br>
    <b>3. Strategi Stok &amp; Reorder:</b> Gunakan <i>What-If Simulator</i> di atas untuk menentukan ambang batas pesan ulang ke suplier (beserta konversi bahan baku BOM: kg kopi, liter susu, dll.) dan unduh CSV-nya untuk operasional dapur di Proyek 1 (HPPin).<br>
    <b>4. Optimalisasi Shift Karyawan:</b> Heatmap menunjukkan jam sibuk utama terjadi pada pagi hari (<b>07:00–10:00</b>), sehingga penjadwalan barista dan <i>prep</i> bahan baku harus diprioritaskan sebelum pukul 07:00.
  `;
}

async function boot() {
  const res = await fetch("data/dashboard_data.json");
  DATA = await res.json();
  document.getElementById("loading-banner").style.display = "none";
  lucide.createIcons();
  initControls();
  renderPage1();
}

boot();
