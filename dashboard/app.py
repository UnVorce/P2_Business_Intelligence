"""
app.py
------
Interactive 2-Page Business Intelligence Dashboard (Streamlit + Plotly)
Cyberpunk 2077 Neon Edition — Proyek 2: Sales & Demand Forecasting (F&B).

Run with:
    streamlit run dashboard/app.py
"""

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Project 2 // F&B Sales Forecasting",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==============================================================================
# CYBERPUNK 2077 THEME & GRADIENT STYLING
# ==============================================================================
CP_YELLOW = "#FCEE0A"
CP_CYAN = "#00F0FF"
CP_MAGENTA = "#FF003C"
CP_PURPLE = "#B829FF"
CP_GREEN = "#00FF9D"
CP_ORANGE = "#FF7B00"
CP_PALETTE = [CP_CYAN, CP_YELLOW, CP_MAGENTA, CP_PURPLE, CP_GREEN, CP_ORANGE]

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Rajdhani:wght@600;700&family=Inter:wght@400;500;600&display=swap');

.stApp {
    background: linear-gradient(135deg, #07080d 0%, #0d101b 55%, #160c1f 100%);
    color: #F1F5F9;
    font-family: 'Inter', sans-serif;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #090b12 0%, #101322 100%);
    border-right: 1px solid rgba(0, 240, 255, 0.25);
}

h1, h2, h3 {
    font-family: 'Rajdhani', sans-serif !important;
    letter-spacing: 0.04em;
    color: #FCEE0A !important;
    text-shadow: 0 0 12px rgba(252, 238, 10, 0.22);
}

.cp-hero {
    background: linear-gradient(90deg, rgba(0, 240, 255, 0.10) 0%, rgba(184, 41, 255, 0.12) 50%, rgba(255, 0, 60, 0.10) 100%);
    border: 1px solid rgba(0, 240, 255, 0.35);
    border-left: 4px solid #FCEE0A;
    border-radius: 10px;
    padding: 16px 20px;
    margin-bottom: 18px;
}

.cp-hero-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    color: #00F0FF;
    text-transform: uppercase;
    margin-bottom: 4px;
}

.cp-hero-title {
    font-family: 'Rajdhani', sans-serif;
    font-size: 1.9rem;
    font-weight: 700;
    color: #FCEE0A;
    margin: 0;
    line-height: 1.15;
}

.cp-hero-sub {
    color: #CBD5E1;
    font-size: 0.92rem;
    margin-top: 6px;
}

.cp-kpi {
    background: linear-gradient(160deg, rgba(20, 24, 40, 0.92) 0%, rgba(12, 15, 26, 0.96) 100%);
    border: 1px solid rgba(0, 240, 255, 0.28);
    border-radius: 10px;
    padding: 14px 16px;
    position: relative;
    overflow: hidden;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.45);
}

.cp-kpi::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #FCEE0A 0%, #00F0FF 55%, #FF003C 100%);
}

.cp-kpi-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94A3B8;
}

.cp-kpi-val {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.55rem;
    font-weight: 700;
    color: #FFFFFF;
    margin-top: 4px;
}

.cp-kpi-delta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: #00F0FF;
    margin-top: 4px;
}

.cp-kpi-delta.warn {
    color: #FCEE0A;
}

.cp-kpi-delta.hot {
    color: #FF003C;
}

.cp-insight {
    background: linear-gradient(135deg, rgba(0, 240, 255, 0.08) 0%, rgba(252, 238, 10, 0.06) 100%);
    border: 1px solid rgba(0, 240, 255, 0.35);
    border-left: 4px solid #00F0FF;
    border-radius: 10px;
    padding: 16px 20px;
    color: #E2E8F0;
    line-height: 1.65;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}
.stTabs [data-baseweb="tab"] {
    background-color: rgba(20, 24, 40, 0.85);
    border: 1px solid rgba(0, 240, 255, 0.22);
    border-radius: 8px;
    color: #CBD5E1;
    padding: 6px 14px;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(90deg, rgba(0, 240, 255, 0.20), rgba(252, 238, 10, 0.16)) !important;
    border-color: #FCEE0A !important;
    color: #FCEE0A !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def apply_cyber_layout(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(16, 19, 34, 0.75)",
        plot_bgcolor="rgba(9, 11, 20, 0.65)",
        font=dict(family="Inter, sans-serif", color="#E2E8F0"),
        title_font=dict(family="Rajdhani, sans-serif", size=17, color=CP_YELLOW),
        xaxis=dict(gridcolor="rgba(0, 240, 255, 0.10)", zerolinecolor="rgba(0, 240, 255, 0.18)"),
        yaxis=dict(gridcolor="rgba(0, 240, 255, 0.10)", zerolinecolor="rgba(0, 240, 255, 0.18)"),
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
    )
    return fig


def render_kpi_card(label: str, value: str, delta: str = "", delta_cls: str = "") -> str:
    delta_html = f'<div class="cp-kpi-delta {delta_cls}">{delta}</div>' if delta else ""
    return (
        f'<div class="cp-kpi">'
        f'<div class="cp-kpi-label">{label}</div>'
        f'<div class="cp-kpi-val">{value}</div>'
        f'{delta_html}'
        f"</div>"
    )


BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"


@st.cache_data
def load_data():
    tx = pd.read_csv(PROCESSED_DIR / "cleaned_transactions.csv", parse_dates=["transaction_date"])
    daily = pd.read_csv(PROCESSED_DIR / "daily_sales_overall.csv", parse_dates=["date"])
    metrics_rev = pd.read_csv(PROCESSED_DIR / "model_comparison_metrics.csv")
    metrics_qty = pd.read_csv(PROCESSED_DIR / "model_comparison_metrics_qty.csv")
    test_comp = pd.read_csv(PROCESSED_DIR / "forecast_test_actual_vs_pred.csv", parse_dates=["date"])
    future_rev = pd.read_csv(PROCESSED_DIR / "forecast_future_30d.csv", parse_dates=["date"])
    future_qty = pd.read_csv(PROCESSED_DIR / "forecast_future_30d_qty.csv", parse_dates=["date"])
    forecast_store = pd.read_csv(PROCESSED_DIR / "forecast_by_store_30d.csv", parse_dates=["date"])
    forecast_cat = pd.read_csv(PROCESSED_DIR / "forecast_by_category_30d.csv", parse_dates=["date"])
    store_sum = pd.read_csv(PROCESSED_DIR / "store_forecast_summary.csv")
    cat_reorder = pd.read_csv(PROCESSED_DIR / "category_reorder_recommendations.csv")
    return (
        tx,
        daily,
        metrics_rev,
        metrics_qty,
        test_comp,
        future_rev,
        future_qty,
        forecast_store,
        forecast_cat,
        store_sum,
        cat_reorder,
    )


(
    tx,
    daily,
    metrics_rev,
    metrics_qty,
    test_comp,
    future_rev,
    future_qty,
    forecast_store,
    forecast_cat,
    store_sum,
    cat_reorder,
) = load_data()

# Sidebar navigation & info
st.sidebar.markdown(
    f"<div style='font-family:Rajdhani,sans-serif;font-size:1.5rem;font-weight:700;color:{CP_YELLOW};'>"
    "⚡ NIGHT CITY BI // F&B</div>"
    "<div style='font-family:JetBrains Mono,monospace;font-size:0.75rem;color:#00F0FF;margin-bottom:10px;'>"
    "PROYEK 2 • KELOMPOK 7 • 2026</div>",
    unsafe_allow_html=True,
)
page = st.sidebar.radio(
    "PILIH HALAMAN DASHBOARD:",
    ["📊 Halaman 1: Business Overview", "📈 Halaman 2: Analytics & Insights (Forecasting)"],
)

st.sidebar.markdown("---")
st.sidebar.info(
    "**Dataset:** Maven Analytics Coffee Shop Sales (Jan–Jun 2023, 149.116 transaksi, 3 lokasi toko).\n\n"
    "**Topik:** Sales & Demand Forecasting untuk Optimalisasi Stok & Reorder Point."
)


# ==============================================================================
# HALAMAN 1 : BUSINESS OVERVIEW
# ==============================================================================
if page == "📊 Halaman 1: Business Overview":
    st.markdown(
        '<div class="cp-hero">'
        '<div class="cp-hero-tag">SYSTEM // PAGE 01 — EXECUTIVE TELEMETRY</div>'
        '<div class="cp-hero-title">📊 Business Overview — F&B Operations</div>'
        '<div class="cp-hero-sub">Gambaran umum performa penjualan, tren waktu, pola jam sibuk, serta perbandingan cabang & produk.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    # Filters
    st.sidebar.subheader("Filter Data (Halaman 1)")
    min_d, max_d = tx["transaction_date"].min().date(), tx["transaction_date"].max().date()
    date_range = st.sidebar.date_input("Rentang Tanggal", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    stores = sorted(tx["store_location"].unique().tolist())
    sel_stores = st.sidebar.multiselect("Lokasi Toko", stores, default=stores)
    cats = sorted(tx["product_category"].unique().tolist())
    sel_cats = st.sidebar.multiselect("Kategori Produk", cats, default=cats)

    if isinstance(date_range, (tuple, list)):
        if len(date_range) == 2:
            start_d, end_d = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
        elif len(date_range) == 1:
            start_d = end_d = pd.to_datetime(date_range[0])
        else:
            start_d, end_d = pd.to_datetime(min_d), pd.to_datetime(max_d)
    else:
        start_d = end_d = pd.to_datetime(date_range)

    f_tx = tx[
        (tx["transaction_date"] >= start_d)
        & (tx["transaction_date"] <= end_d)
        & (tx["store_location"].isin(sel_stores))
        & (tx["product_category"].isin(sel_cats))
    ]

    # KPI Row
    total_rev = f_tx["total_revenue"].sum()
    total_orders = f_tx["transaction_id"].nunique()
    total_qty = int(f_tx["transaction_qty"].sum())
    aov = total_rev / total_orders if total_orders > 0 else 0.0
    n_days_sel = max(1, f_tx["transaction_date"].nunique())

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(render_kpi_card("Total Revenue", f"${total_rev:,.2f}", f"Avg ${total_rev / n_days_sel:,.0f}/hari"), unsafe_allow_html=True)
    c2.markdown(render_kpi_card("Total Transaksi", f"{total_orders:,}", f"{total_orders / n_days_sel:,.0f} order/hari", "warn"), unsafe_allow_html=True)
    c3.markdown(render_kpi_card("Total Item Terjual", f"{total_qty:,}", f"{total_qty / n_days_sel:,.0f} unit/hari"), unsafe_allow_html=True)
    c4.markdown(render_kpi_card("Average Order Value", f"${aov:,.2f}", f"{n_days_sel} hari aktif", "hot"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Row 1: Daily Trend + Monthly Revenue
    col_left, col_right = st.columns([2, 1])

    with col_left:
        daily_f = (
            f_tx.groupby("transaction_date", as_index=False)["total_revenue"]
            .sum()
            .sort_values("transaction_date")
        )
        daily_f["MA_7d"] = daily_f["total_revenue"].rolling(7).mean()
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=daily_f["transaction_date"], y=daily_f["total_revenue"],
            mode="lines", name="Daily Revenue",
            line=dict(color="rgba(0, 240, 255, 0.45)", width=1.4),
            fill="tozeroy", fillcolor="rgba(0, 240, 255, 0.07)"
        ))
        fig_trend.add_trace(go.Scatter(
            x=daily_f["transaction_date"], y=daily_f["MA_7d"],
            mode="lines", name="7-Day Moving Avg", line=dict(color=CP_YELLOW, width=2.8)
        ))
        fig_trend.update_layout(
            title="Tren Revenue Harian & Moving Average 7-Hari",
            xaxis_title="Tanggal", yaxis_title="Revenue ($)", hovermode="x unified"
        )
        st.plotly_chart(apply_cyber_layout(fig_trend, 380), width="stretch")

    with col_right:
        monthly_f = (
            f_tx.groupby("year_month", as_index=False)["total_revenue"]
            .sum()
            .sort_values("year_month")
        )
        fig_month = px.bar(
            monthly_f, x="year_month", y="total_revenue", text_auto=".2s",
            title="Total Revenue per Bulan",
            labels={"year_month": "Bulan", "total_revenue": "Revenue ($)"},
            color="total_revenue",
            color_continuous_scale=[[0, CP_PURPLE], [0.5, CP_CYAN], [1, CP_YELLOW]],
        )
        fig_month.update_coloraxes(showscale=False)
        st.plotly_chart(apply_cyber_layout(fig_month, 380), width="stretch")

    # Row 2: Store comparison, Category breakdown, Hourly pattern
    c_a, c_b, c_c = st.columns(3)

    with c_a:
        store_f = (
            f_tx.groupby("store_location", as_index=False)
            .agg(total_revenue=("total_revenue", "sum"), total_qty=("transaction_qty", "sum"))
            .sort_values("total_revenue", ascending=True)
        )
        fig_store = px.bar(
            store_f, x="total_revenue", y="store_location", orientation="h", text_auto=".2s",
            title="Perbandingan Revenue per Lokasi Toko",
            labels={"total_revenue": "Revenue ($)", "store_location": "Lokasi"},
            color_discrete_sequence=[CP_CYAN],
        )
        st.plotly_chart(apply_cyber_layout(fig_store, 360), width="stretch")

    with c_b:
        cat_f = (
            f_tx.groupby("product_category", as_index=False)["total_revenue"]
            .sum()
            .sort_values("total_revenue", ascending=True)
        )
        fig_cat = px.bar(
            cat_f, x="total_revenue", y="product_category", orientation="h", text_auto=".2s",
            title="Revenue per Kategori Produk",
            labels={"total_revenue": "Revenue ($)", "product_category": "Kategori"},
            color_discrete_sequence=[CP_MAGENTA],
        )
        st.plotly_chart(apply_cyber_layout(fig_cat, 360), width="stretch")

    with c_c:
        hour_f = f_tx.groupby("hour", as_index=False)["transaction_qty"].sum()
        fig_hour = px.area(
            hour_f, x="hour", y="transaction_qty",
            title="Pola Jam Sibuk (Total Item Terjual/Jam)",
            labels={"hour": "Jam Operasional", "transaction_qty": "Qty Terjual"},
            color_discrete_sequence=[CP_GREEN],
        )
        st.plotly_chart(apply_cyber_layout(fig_hour, 360), width="stretch")

    # Row 3 (NEW): Heatmap Hari x Jam + Top-10 Produk Terlaris + Weekday vs Weekend
    r3_a, r3_b = st.columns([1.2, 1])

    with r3_a:
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        heat_df = (
            f_tx.groupby(["day_name", "hour"], as_index=False)["transaction_qty"]
            .sum()
            .pivot(index="day_name", columns="hour", values="transaction_qty")
            .reindex(day_order)
            .fillna(0)
        )
        fig_heat = px.imshow(
            heat_df,
            aspect="auto",
            title="Heatmap Intensitas Transaksi (Hari × Jam Operasional)",
            labels=dict(x="Jam", y="Hari", color="Qty"),
            color_continuous_scale=[[0, "#0A0C16"], [0.35, CP_PURPLE], [0.7, CP_CYAN], [1, CP_YELLOW]],
        )
        st.plotly_chart(apply_cyber_layout(fig_heat, 370), width="stretch")

    with r3_b:
        top_prod = (
            f_tx.groupby("product_type", as_index=False)["total_revenue"]
            .sum()
            .sort_values("total_revenue", ascending=False)
            .head(10)
            .sort_values("total_revenue", ascending=True)
        )
        fig_top = px.bar(
            top_prod, x="total_revenue", y="product_type", orientation="h", text_auto=".2s",
            title="Top 10 Tipe Produk (Berdasarkan Revenue)",
            labels={"total_revenue": "Revenue ($)", "product_type": "Tipe Produk"},
            color="total_revenue",
            color_continuous_scale=[[0, CP_MAGENTA], [0.5, CP_PURPLE], [1, CP_CYAN]],
        )
        fig_top.update_coloraxes(showscale=False)
        st.plotly_chart(apply_cyber_layout(fig_top, 370), width="stretch")


# ==============================================================================
# HALAMAN 2 : ANALYTICS & INSIGHTS (SALES FORECASTING)
# ==============================================================================
else:
    st.markdown(
        '<div class="cp-hero">'
        '<div class="cp-hero-tag">NEURAL FORECAST ENGINE // PAGE 02 — ANALYTICS & INSIGHTS</div>'
        '<div class="cp-hero-title">📈 Sales Forecasting & Inventory Decision Support</div>'
        '<div class="cp-hero-sub">Evaluasi multi-model (Out-of-Time Juni 2023 & Walk-Forward CV), prediksi 30 hari (Juli 2023), serta simulator What-If Reorder Point.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    best_row = metrics_rev.iloc[0]
    next30_rev = future_rev["forecast"].sum()
    next30_qty = future_qty["forecast"].sum()
    last30_rev = test_comp["actual"].sum()
    growth_pct = (next30_rev - last30_rev) / last30_rev * 100.0

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(render_kpi_card("Model Juara (CV-WAPE)", str(best_row["Model"]), f"CV-WAPE: {best_row['CV_WAPE_pct']:.2f}%"), unsafe_allow_html=True)
    k2.markdown(render_kpi_card("Test WAPE (Juni 2023)", f"{best_row['WAPE_pct']:.2f}%", f"MAE: ${best_row['MAE']:,.2f}/hari", "warn"), unsafe_allow_html=True)
    k3.markdown(render_kpi_card("Proyeksi Revenue (Juli)", f"${next30_rev:,.2f}", f"{growth_pct:+.1f}% vs Juni", "hot" if growth_pct < 0 else ""), unsafe_allow_html=True)
    k4.markdown(render_kpi_card("Proyeksi Demand (Juli)", f"{next30_qty:,.0f} unit", f"Avg {next30_qty / 30:,.0f} unit/hari", "warn"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Model Comparison + Actual vs Forecast
    col1, col2 = st.columns([1.1, 1.4])

    with col1:
        st.subheader("Perbandingan Performa Model (Revenue)")
        st.dataframe(
            metrics_rev.style.highlight_min(subset=["MAE", "RMSE", "WAPE_pct", "CV_WAPE_pct"], color="#0d4a4f"),
            width="stretch",
            hide_index=True,
        )
        st.caption(
            "Validasi menggunakan *out-of-time split* (Train: Jan–Mei 2023, Test: Jun 2023) dan "
            "*3-fold Walk-Forward Cross-Validation* tanpa *data leakage*. "
            "Model juara dipilih berdasarkan stabilitas **CV WAPE** (test set tidak dipakai untuk seleksi)."
        )
        with st.expander("Perbandingan Model Quantity / Demand (unit terjual)"):
            st.dataframe(
                metrics_qty.style.highlight_min(subset=["MAE", "RMSE", "WAPE_pct", "CV_WAPE_pct"], color="#0d4a4f"),
                width="stretch",
                hide_index=True,
            )

    with col2:
        st.subheader("Actual vs Forecast pada Periode Uji (Juni 2023)")
        model_cols = [c for c in test_comp.columns if c not in ("date", "actual")]
        default_models = [best_row["Model"], "Seasonal Naive (7d)"]
        selected_models = st.multiselect("Pilih Model untuk Ditampilkan:", model_cols, default=default_models)

        fig_avf = go.Figure()
        fig_avf.add_trace(go.Scatter(
            x=test_comp["date"], y=test_comp["actual"],
            mode="lines+markers", name="Actual (Juni 2023)",
            line=dict(color="#FFFFFF", width=2.8), marker=dict(color=CP_YELLOW, size=5)
        ))
        for i, m in enumerate(selected_models):
            fig_avf.add_trace(go.Scatter(
                x=test_comp["date"], y=test_comp[m],
                mode="lines", name=m,
                line=dict(color=CP_PALETTE[i % len(CP_PALETTE)], width=2.2, dash="dash")
            ))
        fig_avf.update_layout(
            xaxis_title="Tanggal (Juni 2023)", yaxis_title="Daily Revenue ($)", hovermode="x unified"
        )
        st.plotly_chart(apply_cyber_layout(fig_avf, 360), width="stretch")

    # 30-Day Future Forecast with Prediction Interval
    st.subheader("Prediksi Revenue 30 Hari Ke Depan (Juli 2023) — 80% & 95% Prediction Interval")
    hist_tail = daily.tail(60)
    fig_fut = go.Figure()
    fig_fut.add_trace(go.Scatter(
        x=hist_tail["date"], y=hist_tail["total_revenue"],
        mode="lines", name="Historis (60 Hari Terakhir)", line=dict(color="#94A3B8", width=2)
    ))
    fig_fut.add_trace(go.Scatter(
        x=pd.concat([future_rev["date"], future_rev["date"][::-1]]),
        y=pd.concat([future_rev["upper_95"], future_rev["lower_95"][::-1]]),
        fill="toself", fillcolor="rgba(184, 41, 255, 0.16)",
        line=dict(color="rgba(255,255,255,0)"), name="95% Prediction Interval"
    ))
    fig_fut.add_trace(go.Scatter(
        x=pd.concat([future_rev["date"], future_rev["date"][::-1]]),
        y=pd.concat([future_rev["upper_80"], future_rev["lower_80"][::-1]]),
        fill="toself", fillcolor="rgba(0, 240, 255, 0.25)",
        line=dict(color="rgba(255,255,255,0)"), name="80% Prediction Interval"
    ))
    fig_fut.add_trace(go.Scatter(
        x=future_rev["date"], y=future_rev["forecast"],
        mode="lines+markers", name=f"Forecast ({best_row['Model']})",
        line=dict(color=CP_YELLOW, width=3), marker=dict(color=CP_CYAN, size=5)
    ))
    fig_fut.update_layout(xaxis_title="Tanggal", yaxis_title="Revenue ($)", hovermode="x unified")
    st.plotly_chart(apply_cyber_layout(fig_fut, 400), width="stretch")

    # Forecast 30 hari per toko & per kategori (line chart)
    st.subheader("Forecast 30 Hari per Lokasi Toko & per Kategori Produk (Juli 2023)")
    tab_store, tab_cat = st.tabs(["Per Lokasi Toko", "Per Kategori Produk"])
    with tab_store:
        fig_fc_store = px.line(
            forecast_store, x="date", y="forecast_total_revenue", color="store_location",
            labels={"date": "Tanggal", "forecast_total_revenue": "Forecast Revenue ($)", "store_location": "Lokasi"},
            color_discrete_sequence=[CP_CYAN, CP_YELLOW, CP_MAGENTA],
        )
        fig_fc_store.update_layout(hovermode="x unified")
        st.plotly_chart(apply_cyber_layout(fig_fc_store, 340), width="stretch")
    with tab_cat:
        fig_fc_cat = px.line(
            forecast_cat, x="date", y="forecast_total_qty", color="product_category",
            labels={"date": "Tanggal", "forecast_total_qty": "Forecast Qty (unit)", "product_category": "Kategori"},
            color_discrete_sequence=CP_PALETTE,
        )
        fig_fc_cat.update_layout(hovermode="x unified")
        st.plotly_chart(apply_cyber_layout(fig_fc_cat, 340), width="stretch")

    # Store & Category Recommendations
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Ringkasan Forecast per Lokasi Toko")
        st.caption("Metrik dalam **USD (revenue)** — bukan unit fisik, lihat kolom `metric_unit`.")
        st.dataframe(store_sum, width="stretch", hide_index=True)

    with c_right:
        st.subheader("Rekomendasi Safety Stock & Reorder Point (Baseline 2 Hari)")
        st.caption("Kolom `rop_2d_lead_*` = konversi ROP porsi ke **kebutuhan bahan baku** (BOM estimasi per unit menu).")
        st.dataframe(cat_reorder, width="stretch", hide_index=True)

    # NEW: What-If Inventory & BOM Simulator
    st.markdown("---")
    st.subheader("⚡ What-If Simulator — Safety Stock, Reorder Point & Kebutuhan Bahan Baku (BOM)")
    st.caption(
        "Ubah asumsi *Lead Time* pengiriman suplier dan *Service Level* untuk mensimulasikan ambang batas stok minimum secara *real-time*."
    )
    sim_c1, sim_c2 = st.columns(2)
    with sim_c1:
        lead_time_sim = st.slider("Lead Time Pengiriman Suplier (Hari)", min_value=1, max_value=7, value=2, step=1)
    with sim_c2:
        sl_options = {"90% (z = 1.28)": 1.2816, "95% (z = 1.65)": 1.6449, "98% (z = 2.05)": 2.0537, "99% (z = 2.33)": 2.3263}
        sl_label = st.select_slider("Target Service Level (Anti-Stockout)", options=list(sl_options.keys()), value="95% (z = 1.65)")
        z_val = sl_options[sl_label]

    # Recover base residual sigma from baseline (lead_time=2, z=1.645)
    base_z = 1.645
    base_lt_sqrt = np.sqrt(2.0)
    sim_rows = []
    for _, r in cat_reorder.iterrows():
        sigma_est = r["recommended_safety_stock"] / (base_z * base_lt_sqrt)
        ss_new = int(np.ceil(z_val * sigma_est * np.sqrt(lead_time_sim)))
        rop_new = int(np.ceil(r["avg_daily_forecast_next30d"] * lead_time_sim + ss_new))
        scale = rop_new / max(1, r["recommended_reorder_point_2d_lead"])

        bom_note = []
        if pd.notna(r.get("rop_2d_lead_biji_kopi_gr")):
            bom_note.append(f"{r['rop_2d_lead_biji_kopi_gr'] * scale / 1000:.1f} kg kopi")
        if pd.notna(r.get("rop_2d_lead_susu_ml")):
            bom_note.append(f"{r['rop_2d_lead_susu_ml'] * scale / 1000:.1f} L susu")
        if pd.notna(r.get("rop_2d_lead_teh_sedeng_gr")):
            bom_note.append(f"{r['rop_2d_lead_teh_sedeng_gr'] * scale / 1000:.1f} kg teh")
        if pd.notna(r.get("rop_2d_lead_kue_pastry_pcs")):
            bom_note.append(f"{int(np.ceil(r['rop_2d_lead_kue_pastry_pcs'] * scale))} pcs pastry")
        if pd.notna(r.get("rop_2d_lead_bubuk_coklat_gr")):
            bom_note.append(f"{r['rop_2d_lead_bubuk_coklat_gr'] * scale / 1000:.1f} kg coklat")
        if pd.notna(r.get("rop_2d_lead_sirup_perisa_ml")):
            bom_note.append(f"{r['rop_2d_lead_sirup_perisa_ml'] * scale / 1000:.1f} L sirup")

        sim_rows.append({
            "Kategori": r["product_category"],
            "Forecast Harian": f"{r['avg_daily_forecast_next30d']:.1f} unit",
            "Safety Stock Simulasi": ss_new,
            "Reorder Point Simulasi (Porsi)": rop_new,
            "Estimasi Bahan Baku (BOM)": " + ".join(bom_note) if bom_note else "-",
        })
    st.dataframe(pd.DataFrame(sim_rows), width="stretch", hide_index=True)

    # Actionable Insights
    st.markdown("---")
    st.subheader("💡 Insight Utama & Rekomendasi Keputusan Bisnis")
    st.markdown(
        f"""
        <div class="cp-insight">
        <b>1. Tren Pertumbuhan Konsisten:</b> Revenue harian meningkat kuat dari Januari hingga Juni 2023 dan diproyeksikan mencapai <b>${next30_rev:,.0f}</b> pada Juli 2023 (<b>{growth_pct:+.1f}%</b> vs Juni).<br>
        <b>2. Model Robust:</b> <b>{best_row['Model']}</b> mencapai stabilitas terbaik (CV-WAPE <b>{best_row['CV_WAPE_pct']:.2f}%</b>, Test WAPE <b>{best_row['WAPE_pct']:.2f}%</b>, MAE <b>${best_row['MAE']:,.2f}/hari</b>), jauh mengungguli baseline <i>Seasonal Naive</i>.<br>
        <b>3. Strategi Stok & Reorder:</b> Gunakan <i>What-If Simulator</i> di atas untuk menentukan ambang batas pesan ulang ke suplier (beserta konversi bahan baku BOM: kg kopi, liter susu, dll.) yang selaras dengan modul <i>Alert & 1-Click Reorder</i> di Proyek 1 (HPPin).<br>
        <b>4. Optimalisasi Shift Karyawan:</b> Heatmap menunjukkan jam sibuk utama terjadi pada pagi hari (<b>07:00–10:00</b>), sehingga penjadwalan barista dan <i>prep</i> bahan baku harus diprioritaskan sebelum pukul 07:00.
        </div>
        """,
        unsafe_allow_html=True,
    )
