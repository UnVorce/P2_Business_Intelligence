"""
03_generate_charts.py
---------------------
Generates high-resolution PNG charts for PPT slides and a standalone
interactive HTML 2-page BI dashboard in outputs/.
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
CHART_DIR = BASE_DIR / "outputs" / "charts"
OUTPUT_DIR = BASE_DIR / "outputs"


def generate_png_charts() -> None:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    tx = pd.read_csv(PROCESSED_DIR / "cleaned_transactions.csv", parse_dates=["transaction_date"])
    daily = pd.read_csv(PROCESSED_DIR / "daily_sales_overall.csv", parse_dates=["date"])
    metrics = pd.read_csv(PROCESSED_DIR / "model_comparison_metrics.csv")
    test_comp = pd.read_csv(PROCESSED_DIR / "forecast_test_actual_vs_pred.csv", parse_dates=["date"])
    future_rev = pd.read_csv(PROCESSED_DIR / "forecast_future_30d.csv", parse_dates=["date"])
    cat_reorder = pd.read_csv(PROCESSED_DIR / "category_reorder_recommendations.csv")

    # 1. Business Overview Multi-Panel
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    fig.suptitle("Halaman 1: Business Overview — Coffee Shop Sales (Jan–Jun 2023)", fontsize=15, fontweight="bold")

    # Panel A: Daily Trend
    ax = axes[0, 0]
    ax.plot(daily["date"], daily["total_revenue"], color="#9ecae1", lw=1.2, label="Daily Revenue")
    ax.plot(daily["date"], daily["total_revenue"].rolling(7).mean(), color="#08519c", lw=2.4, label="7-Day MA")
    ax.set_title("Tren Revenue Harian ($)", fontweight="bold")
    ax.legend()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))

    # Panel B: Monthly Revenue
    ax = axes[0, 1]
    monthly = tx.groupby("year_month")["total_revenue"].sum()
    bars = ax.bar(monthly.index, monthly.values, color="#2b8cbe")
    ax.set_title("Total Revenue per Bulan ($)", fontweight="bold")
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1500, f"${b.get_height()/1000:.1f}k", ha="center", fontsize=9)

    # Panel C: Store Location
    ax = axes[1, 0]
    store_rev = tx.groupby("store_location")["total_revenue"].sum().sort_values()
    bars = ax.barh(store_rev.index, store_rev.values, color="#1b9e77")
    ax.set_title("Revenue per Lokasi Toko ($)", fontweight="bold")
    for b in bars:
        ax.text(b.get_width() + 2000, b.get_y() + b.get_height() / 2, f"${b.get_width():,.0f}", va="center", fontsize=9)
    ax.set_xlim(0, store_rev.max() * 1.18)

    # Panel D: Top Categories
    ax = axes[1, 1]
    cat_rev = tx.groupby("product_category")["total_revenue"].sum().sort_values()
    bars = ax.barh(cat_rev.index, cat_rev.values, color="#d95f02")
    ax.set_title("Revenue per Kategori Produk ($)", fontweight="bold")
    for b in bars:
        ax.text(b.get_width() + 2000, b.get_y() + b.get_height() / 2, f"${b.get_width():,.0f}", va="center", fontsize=8)
    ax.set_xlim(0, cat_rev.max() * 1.18)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(CHART_DIR / "01_business_overview.png", dpi=180)
    plt.close(fig)

    # 2. Model Comparison (WAPE & MAE)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    m_sorted = metrics.sort_values("WAPE_pct", ascending=False)
    colors = ["#08519c" if m == metrics.iloc[0]["Model"] else "#9ecae1" for m in m_sorted["Model"]]

    axes[0].barh(m_sorted["Model"], m_sorted["WAPE_pct"], color=colors)
    axes[0].set_title("Perbandingan WAPE (%) — Lebih Kecil Lebih Baik", fontweight="bold")
    axes[0].set_xlabel("WAPE (%)")
    for i, v in enumerate(m_sorted["WAPE_pct"]):
        axes[0].text(v + 0.2, i, f"{v:.2f}%", va="center", fontsize=9)
    axes[0].set_xlim(0, m_sorted["WAPE_pct"].max() * 1.18)

    axes[1].barh(m_sorted["Model"], m_sorted["MAE"], color=colors)
    axes[1].set_title("Perbandingan MAE ($/hari) — Lebih Kecil Lebih Baik", fontweight="bold")
    axes[1].set_xlabel("MAE ($)")
    for i, v in enumerate(m_sorted["MAE"]):
        axes[1].text(v + 12, i, f"${v:,.1f}", va="center", fontsize=9)
    axes[1].set_xlim(0, m_sorted["MAE"].max() * 1.18)

    plt.tight_layout()
    fig.savefig(CHART_DIR / "02_model_comparison.png", dpi=180)
    plt.close(fig)

    # 3. Actual vs Forecast (June 2023 Holdout)
    best_model = metrics.iloc[0]["Model"]
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(test_comp["date"], test_comp["actual"], color="#111111", lw=2.5, marker="o", ms=4, label="Actual (Juni 2023)")
    ax.plot(test_comp["date"], test_comp[best_model], color="#08519c", lw=2.2, ls="--", label=f"Best: {best_model} (WAPE {metrics.iloc[0]['WAPE_pct']:.2f}%)")
    comparison_styles = {
        "LightGBM Regressor": ("#1b9e77", ":", "LightGBM Regressor"),
        "Seasonal Naive (7d)": ("#d95f02", "-.", "Baseline: Seasonal Naive (7d)"),
    }
    for m, (color, ls, label) in comparison_styles.items():
        if m in test_comp.columns and m != best_model:
            ax.plot(test_comp["date"], test_comp[m], color=color, lw=1.6, ls=ls, alpha=0.8, label=label)
    ax.set_title("Actual vs Forecast pada Periode Uji Out-of-Time (Juni 2023)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Daily Revenue ($)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend()
    plt.tight_layout()
    fig.savefig(CHART_DIR / "03_actual_vs_forecast_test.png", dpi=180)
    plt.close(fig)

    # 4. 30-Day Future Forecast (July 2023)
    hist_tail = daily.tail(60)
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(hist_tail["date"], hist_tail["total_revenue"], color="#4a5568", lw=2, label="Historis (60 Hari Terakhir)")
    ax.fill_between(future_rev["date"], future_rev["lower_95"], future_rev["upper_95"], color="#2b8cbe", alpha=0.15, label="95% Prediction Interval")
    ax.fill_between(future_rev["date"], future_rev["lower_80"], future_rev["upper_80"], color="#2b8cbe", alpha=0.30, label="80% Prediction Interval")
    ax.plot(future_rev["date"], future_rev["forecast"], color="#08519c", lw=2.5, marker="o", ms=3.5, label=f"Forecast 30 Hari ({best_model})")
    ax.axvline(daily["date"].max(), color="#e53e3e", ls="--", lw=1.2, label="Batas Data Historis")
    ax.set_title("Prediksi Revenue 30 Hari Ke Depan (Juli 2023)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Daily Revenue ($)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(loc="upper left")
    plt.tight_layout()
    fig.savefig(CHART_DIR / "04_future_30d_forecast.png", dpi=180)
    plt.close(fig)

    # 5. Category Reorder Points
    fig, ax = plt.subplots(figsize=(10, 5))
    cat_s = cat_reorder.sort_values("recommended_reorder_point_2d_lead", ascending=True)
    ax.barh(cat_s["product_category"], cat_s["recommended_reorder_point_2d_lead"], color="#2b8cbe", label="Reorder Point (Lead Time 2 Hari)")
    ax.barh(cat_s["product_category"], cat_s["recommended_safety_stock"], color="#08519c", label="Safety Stock (95% Service Level)")
    ax.set_title("Rekomendasi Safety Stock & Reorder Point Harian per Kategori", fontsize=13, fontweight="bold")
    ax.set_xlabel("Jumlah Unit / Porsi")
    for i, (rp, ss) in enumerate(zip(cat_s["recommended_reorder_point_2d_lead"], cat_s["recommended_safety_stock"])):
        ax.text(rp + 25, i, f"ROP: {rp} (SS: {ss})", va="center", fontsize=9)
    ax.set_xlim(0, cat_s["recommended_reorder_point_2d_lead"].max() * 1.25)
    ax.legend()
    plt.tight_layout()
    fig.savefig(CHART_DIR / "05_category_reorder_points.png", dpi=180)
    plt.close(fig)


def generate_standalone_html() -> None:
    """Create a truly standalone (offline) interactive HTML report: charts + metrics & reorder tables."""
    tx = pd.read_csv(PROCESSED_DIR / "cleaned_transactions.csv", parse_dates=["transaction_date"])
    daily = pd.read_csv(PROCESSED_DIR / "daily_sales_overall.csv", parse_dates=["date"])
    metrics = pd.read_csv(PROCESSED_DIR / "model_comparison_metrics.csv")
    test_comp = pd.read_csv(PROCESSED_DIR / "forecast_test_actual_vs_pred.csv", parse_dates=["date"])
    future_rev = pd.read_csv(PROCESSED_DIR / "forecast_future_30d.csv", parse_dates=["date"])
    cat_reorder = pd.read_csv(PROCESSED_DIR / "category_reorder_recommendations.csv")

    best_model = metrics.iloc[0]["Model"]

    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            "Halaman 1: Tren Revenue Harian & 7-Day MA",
            "Halaman 1: Total Revenue per Lokasi Toko",
            f"Halaman 2: Actual vs Forecast ({best_model}, Juni 2023)",
            "Halaman 2: Prediksi Revenue 30 Hari Ke Depan (Juli 2023)",
        ),
        vertical_spacing=0.14, horizontal_spacing=0.08
    )

    fig.add_trace(go.Scatter(x=daily["date"], y=daily["total_revenue"], name="Daily Revenue", line=dict(color="#9ecae1")), row=1, col=1)
    fig.add_trace(go.Scatter(x=daily["date"], y=daily["total_revenue"].rolling(7).mean(), name="7-Day MA", line=dict(color="#08519c", width=2.5)), row=1, col=1)

    store_rev = tx.groupby("store_location", as_index=False)["total_revenue"].sum().sort_values("total_revenue")
    fig.add_trace(go.Bar(x=store_rev["store_location"], y=store_rev["total_revenue"], name="Store Revenue", marker_color="#1b9e77"), row=1, col=2)

    fig.add_trace(go.Scatter(x=test_comp["date"], y=test_comp["actual"], name="Actual (Juni)", line=dict(color="#111111", width=2.5)), row=2, col=1)
    fig.add_trace(go.Scatter(x=test_comp["date"], y=test_comp[best_model], name=f"Pred ({best_model})", line=dict(color="#08519c", dash="dash")), row=2, col=1)
    if "Seasonal Naive (7d)" in test_comp.columns and best_model != "Seasonal Naive (7d)":
        fig.add_trace(go.Scatter(x=test_comp["date"], y=test_comp["Seasonal Naive (7d)"], name="Baseline (Naive)", line=dict(color="#d95f02", dash="dot")), row=2, col=1)

    hist_tail = daily.tail(45)
    fig.add_trace(go.Scatter(x=hist_tail["date"], y=hist_tail["total_revenue"], name="Historis", line=dict(color="#4a5568")), row=2, col=2)
    fig.add_trace(go.Scatter(
        x=pd.concat([future_rev["date"], future_rev["date"][::-1]]),
        y=pd.concat([future_rev["upper_95"], future_rev["lower_95"][::-1]]),
        fill="toself", fillcolor="rgba(43, 140, 190, 0.2)", line=dict(color="rgba(255,255,255,0)"),
        name="95% PI"
    ), row=2, col=2)
    fig.add_trace(go.Scatter(x=future_rev["date"], y=future_rev["forecast"], name="Forecast (Juli)", line=dict(color="#08519c", width=2.5)), row=2, col=2)

    fig.update_layout(
        title_text="Dashboard BI Interaktif (Standalone) — Sales Forecasting Bisnis F&B (Kelompok 7)",
        height=850, hovermode="x unified", template="plotly_white"
    )

    # Tabel metrik error (syarat spesifikasi: MAE/RMSE/WAPE terlihat juga di HTML standalone)
    metric_cols = ["Model", "MAE", "RMSE", "WAPE_pct", "MAPE_pct", "CV_WAPE_pct"]
    fig_metrics = go.Figure(go.Table(
        header=dict(values=[f"<b>{c}</b>" for c in metric_cols],
                    fill_color="#08519c", font=dict(color="white", size=13), align="center"),
        cells=dict(values=[metrics[c] for c in metric_cols], align="center"),
    ))
    fig_metrics.update_layout(title_text="Halaman 2: Perbandingan 6 Model & Metrik Error (Out-of-Time Test, Juni 2023)", height=330)

    # Tabel reorder point per kategori (termasuk ROP per bahan hasil konversi BOM)
    reorder_cols = [
        c for c in cat_reorder.columns
        if c.startswith("rop_2d_lead_") or c in (
            "product_category", "metric_unit", "avg_daily_forecast_next30d",
            "recommended_safety_stock", "recommended_reorder_point_2d_lead",
        )
    ]
    fig_reorder = go.Figure(go.Table(
        header=dict(values=[f"<b>{c}</b>" for c in reorder_cols],
                    fill_color="#1b9e77", font=dict(color="white", size=13), align="center"),
        cells=dict(values=[cat_reorder[c] for c in reorder_cols], align="center"),
    ))
    fig_reorder.update_layout(title_text="Halaman 2: Safety Stock & Reorder Point per Kategori (Lead Time 2 Hari, SL 95%)", height=330)

    # include_plotlyjs=True menanam plotly.js (~3.5 MB) ke file -> benar-benar offline, tanpa internet
    body = fig.to_html(full_html=False, include_plotlyjs=True)
    body += fig_metrics.to_html(full_html=False, include_plotlyjs=False)
    body += fig_reorder.to_html(full_html=False, include_plotlyjs=False)
    out_html = OUTPUT_DIR / "Dashboard_BI_Proyek2_Standalone.html"
    out_html.write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<title>Dashboard BI Proyek 2 — Standalone</title></head><body>"
        + body + "</body></html>",
        encoding="utf-8",
    )


def main() -> None:
    generate_png_charts()
    generate_standalone_html()
    print("Charts saved to:", CHART_DIR)
    print("Standalone HTML saved to:", OUTPUT_DIR / "Dashboard_BI_Proyek2_Standalone.html")


if __name__ == "__main__":
    main()
