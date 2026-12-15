"""
app.py
------
Interactive 2-Page Business Intelligence Dashboard (Streamlit + Plotly)
for Proyek 2: Sales & Demand Forecasting on Coffee Shop Sales (F&B).

Run with:
    streamlit run dashboard/app.py
"""

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="F&B BI Dashboard — Sales Forecasting",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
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
    return tx, daily, metrics_rev, metrics_qty, test_comp, future_rev, future_qty, forecast_store, forecast_cat, store_sum, cat_reorder


tx, daily, metrics_rev, metrics_qty, test_comp, future_rev, future_qty, forecast_store, forecast_cat, store_sum, cat_reorder = load_data()

# Sidebar navigation & info
st.sidebar.title("☕ F&B BI Dashboard")
st.sidebar.caption("Proyek 2 — Business Intelligence 2026 (Kelompok 7)")
page = st.sidebar.radio(
    "Pilih Halaman Dashboard:",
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
    st.title("📊 Halaman 1: Business Overview")
    st.markdown("Gambaran umum performa penjualan, tren waktu, serta perbandingan lokasi toko dan kategori produk.")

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
        elif len(date_range) == 1:  # user baru memilih satu ujung rentang
            start_d = end_d = pd.to_datetime(date_range[0])
        else:
            start_d, end_d = pd.to_datetime(min_d), pd.to_datetime(max_d)
    else:  # satu tanggal terpilih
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

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Revenue", f"${total_rev:,.2f}")
    c2.metric("Total Transaksi", f"{total_orders:,}")
    c3.metric("Total Item Terjual", f"{total_qty:,}")
    c4.metric("Average Order Value (AOV)", f"${aov:,.2f}")

    st.markdown("---")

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
            mode="lines", name="Daily Revenue", line=dict(color="#9ecae1", width=1.5)
        ))
        fig_trend.add_trace(go.Scatter(
            x=daily_f["transaction_date"], y=daily_f["MA_7d"],
            mode="lines", name="7-Day Moving Avg", line=dict(color="#08519c", width=2.8)
        ))
        fig_trend.update_layout(
            title="Tren Revenue Harian & Moving Average 7-Hari",
            xaxis_title="Tanggal", yaxis_title="Revenue ($)",
            hovermode="x unified", height=380, margin=dict(l=20, r=20, t=50, b=20)
        )
        st.plotly_chart(fig_trend, width='stretch')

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
            color_discrete_sequence=["#2b8cbe"]
        )
        fig_month.update_layout(height=380, margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_month, width='stretch')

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
            color_discrete_sequence=["#1b9e77"]
        )
        fig_store.update_layout(height=360, margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_store, width='stretch')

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
            color_discrete_sequence=["#d95f02"]
        )
        fig_cat.update_layout(height=360, margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_cat, width='stretch')

    with c_c:
        hour_f = f_tx.groupby("hour", as_index=False)["transaction_qty"].sum()
        fig_hour = px.area(
            hour_f, x="hour", y="transaction_qty",
            title="Pola Jam Sibuk (Total Item Terjual/Jam)",
            labels={"hour": "Jam Operasional", "transaction_qty": "Qty Terjual"},
            color_discrete_sequence=["#7570b3"]
        )
        fig_hour.update_layout(height=360, margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_hour, width='stretch')


# ==============================================================================
# HALAMAN 2 : ANALYTICS & INSIGHTS (SALES FORECASTING)
# ==============================================================================
else:
    st.title("📈 Halaman 2: Analytics & Insights — Sales Forecasting")
    st.markdown(
        "Evaluasi multi-model *time-series* & *machine learning* (validasi *out-of-time* Juni 2023 & "
        "*walk-forward CV*), prediksi 30 hari ke depan (Juli 2023), serta rekomendasi stok & *reorder point*."
    )

    best_row = metrics_rev.iloc[0]
    next30_rev = future_rev["forecast"].sum()
    next30_qty = future_qty["forecast"].sum()
    last30_rev = test_comp["actual"].sum()
    growth_pct = (next30_rev - last30_rev) / last30_rev * 100.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Model Terbaik (WAPE Terendah)", best_row["Model"])
    k2.metric("Test WAPE / MAE (Juni 2023)", f"{best_row['WAPE_pct']:.2f}%", f"MAE: ${best_row['MAE']:,.2f}")
    k3.metric("Proyeksi Revenue 30 Hari (Juli)", f"${next30_rev:,.2f}", f"{growth_pct:+.1f}% vs Juni")
    k4.metric("Proyeksi Permintaan Item (Juli)", f"{next30_qty:,.0f} unit")

    st.markdown("---")

    # Model Comparison + Actual vs Forecast
    col1, col2 = st.columns([1.1, 1.4])

    with col1:
        st.subheader("Perbandingan Performa Model (Revenue)")
        st.dataframe(
            metrics_rev.style.highlight_min(subset=["MAE", "RMSE", "WAPE_pct"], color="#d4edda"),
            width='stretch',
            hide_index=True,
        )
        st.caption(
            "Validasi menggunakan *out-of-time split* (Train: Jan–Mei 2023, Test: Jun 2023) dan "
            "*3-fold Walk-Forward Cross-Validation* tanpa *data leakage*. "
            "Model juara dipilih berdasarkan stabilitas **CV WAPE** (test set tidak dipakai untuk seleksi)."
        )
        with st.expander("Perbandingan Model Quantity / Demand (unit terjual)"):
            st.dataframe(
                metrics_qty.style.highlight_min(subset=["MAE", "RMSE", "WAPE_pct"], color="#d4edda"),
                width='stretch',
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
            line=dict(color="#111111", width=2.8)
        ))
        palette = ["#08519c", "#d95f02", "#1b9e77", "#7570b3", "#e7298a", "#66a61e"]
        for i, m in enumerate(selected_models):
            fig_avf.add_trace(go.Scatter(
                x=test_comp["date"], y=test_comp[m],
                mode="lines", name=m,
                line=dict(color=palette[i % len(palette)], width=2, dash="dash")
            ))
        fig_avf.update_layout(
            xaxis_title="Tanggal (Juni 2023)", yaxis_title="Daily Revenue ($)",
            hovermode="x unified", height=360, margin=dict(l=20, r=20, t=20, b=20)
        )
        st.plotly_chart(fig_avf, width='stretch')

    # 30-Day Future Forecast with Prediction Interval
    st.subheader("Prediksi Revenue 30 Hari Ke Depan (Juli 2023) dengan Prediction Interval 80% & 95%")
    hist_tail = daily.tail(60)
    fig_fut = go.Figure()
    fig_fut.add_trace(go.Scatter(
        x=hist_tail["date"], y=hist_tail["total_revenue"],
        mode="lines", name="Historis (60 Hari Terakhir)", line=dict(color="#4a5568", width=2)
    ))
    fig_fut.add_trace(go.Scatter(
        x=pd.concat([future_rev["date"], future_rev["date"][::-1]]),
        y=pd.concat([future_rev["upper_95"], future_rev["lower_95"][::-1]]),
        fill="toself", fillcolor="rgba(43, 140, 190, 0.15)",
        line=dict(color="rgba(255,255,255,0)"), name="95% Prediction Interval"
    ))
    fig_fut.add_trace(go.Scatter(
        x=pd.concat([future_rev["date"], future_rev["date"][::-1]]),
        y=pd.concat([future_rev["upper_80"], future_rev["lower_80"][::-1]]),
        fill="toself", fillcolor="rgba(43, 140, 190, 0.30)",
        line=dict(color="rgba(255,255,255,0)"), name="80% Prediction Interval"
    ))
    fig_fut.add_trace(go.Scatter(
        x=future_rev["date"], y=future_rev["forecast"],
        mode="lines+markers", name=f"Forecast ({best_row['Model']})",
        line=dict(color="#08519c", width=3)
    ))
    fig_fut.update_layout(
        xaxis_title="Tanggal", yaxis_title="Revenue ($)",
        hovermode="x unified", height=400, margin=dict(l=20, r=20, t=20, b=20)
    )
    st.plotly_chart(fig_fut, width='stretch')

    # Forecast 30 hari per toko & per kategori (line chart)
    st.subheader("Forecast 30 Hari per Lokasi Toko & per Kategori Produk (Juli 2023)")
    tab_store, tab_cat = st.tabs(["Per Lokasi Toko", "Per Kategori Produk"])
    with tab_store:
        fig_fc_store = px.line(
            forecast_store, x="date", y="forecast_total_revenue", color="store_location",
            labels={"date": "Tanggal", "forecast_total_revenue": "Forecast Revenue ($)", "store_location": "Lokasi"},
            color_discrete_sequence=["#1b9e77", "#08519c", "#d95f02"],
        )
        fig_fc_store.update_layout(height=340, hovermode="x unified", margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_fc_store, width='stretch')
    with tab_cat:
        fig_fc_cat = px.line(
            forecast_cat, x="date", y="forecast_total_qty", color="product_category",
            labels={"date": "Tanggal", "forecast_total_qty": "Forecast Qty (unit)", "product_category": "Kategori"},
        )
        fig_fc_cat.update_layout(height=340, hovermode="x unified", margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_fc_cat, width='stretch')

    # Store & Category Recommendations
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Ringkasan Forecast per Lokasi Toko")
        st.caption("Metrik dalam **USD (revenue)** — bukan unit fisik, lihat kolom `metric_unit`.")
        st.dataframe(store_sum, width='stretch', hide_index=True)

    with c_right:
        st.subheader("Rekomendasi Safety Stock & Reorder Point per Kategori (Lead Time 2 Hari)")
        st.caption("Kolom `rop_2d_lead_*` = konversi ROP porsi ke **kebutuhan bahan baku** (BOM estimasi per unit menu).")
        st.dataframe(cat_reorder, width='stretch', hide_index=True)

    # Actionable Insights
    st.markdown("---")
    st.subheader("💡 Insight Utama & Rekomendasi Keputusan Bisnis")
    st.success(
        "1. **Tren Pertumbuhan Konsisten:** Revenue harian meningkat kuat dari Januari hingga Juni 2023 dan diproyeksikan "
        f"mencapai **${next30_rev:,.0f}** pada Juli 2023 ({growth_pct:+.1f}% vs Juni).\n"
        f"2. **Model Robust:** **{best_row['Model']}** mencapai akurasi terbaik dengan **WAPE {best_row['WAPE_pct']:.2f}%** "
        f"(MAE **${best_row['MAE']:,.2f}**/hari), mengungguli baseline *Seasonal Naive*.\n"
        "3. **Strategi Stok & Reorder:** Gunakan kolom `recommended_reorder_point_2d_lead` pada kategori *Coffee*, *Tea*, dan *Bakery* "
        "sebagai ambang batas pemesanan ulang otomatis ke suplier; kolom `rop_2d_lead_*` langsung mengonversinya ke kebutuhan bahan baku "
        "(gr biji kopi, ml susu, dst.) selaras dengan fitur *Alert & 1-Click Reorder* di Proyek 1 SaaS.\n"
        "4. **Optimalisasi Shift Karyawan:** Jam sibuk terjadi pada pagi hari (**07:00–10:00**), sehingga penjadwalan barista "
        "dan persiapan bahan baku (*prep*) harus diprioritaskan sebelum pukul 07:00."
    )
