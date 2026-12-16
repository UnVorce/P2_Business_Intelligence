"""
04_export_web_data.py
---------------------
Exports compact, pre-aggregated JSON data for the static/deployable
Cyberpunk 2077 Web Dashboard (web/data/dashboard_data.json).
"""

import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
WEB_DATA_DIR = BASE_DIR / "web" / "data"


def main() -> None:
    WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)

    tx = pd.read_csv(PROCESSED_DIR / "cleaned_transactions.csv")
    daily = pd.read_csv(PROCESSED_DIR / "daily_sales_overall.csv")
    metrics_rev = pd.read_csv(PROCESSED_DIR / "model_comparison_metrics.csv")
    metrics_qty = pd.read_csv(PROCESSED_DIR / "model_comparison_metrics_qty.csv")
    test_comp = pd.read_csv(PROCESSED_DIR / "forecast_test_actual_vs_pred.csv")
    future_rev = pd.read_csv(PROCESSED_DIR / "forecast_future_30d.csv")
    future_qty = pd.read_csv(PROCESSED_DIR / "forecast_future_30d_qty.csv")
    forecast_store = pd.read_csv(PROCESSED_DIR / "forecast_by_store_30d.csv")
    forecast_cat = pd.read_csv(PROCESSED_DIR / "forecast_by_category_30d.csv")
    store_sum = pd.read_csv(PROCESSED_DIR / "store_forecast_summary.csv")
    cat_reorder = pd.read_csv(PROCESSED_DIR / "category_reorder_recommendations.csv")

    # Compact cubes for instant client-side filtering on Page 1
    daily_cube = (
        tx.groupby(["transaction_date", "store_location", "product_category"], as_index=False)
        .agg(
            revenue=("total_revenue", "sum"),
            qty=("transaction_qty", "sum"),
            orders=("transaction_id", "nunique"),
        )
    )
    daily_cube["revenue"] = daily_cube["revenue"].round(2)

    hourly_cube = (
        tx.groupby(["store_location", "product_category", "day_name", "hour"], as_index=False)
        .agg(qty=("transaction_qty", "sum"), revenue=("total_revenue", "sum"))
    )
    hourly_cube["revenue"] = hourly_cube["revenue"].round(2)

    product_cube = (
        tx.groupby(["store_location", "product_category", "product_type"], as_index=False)
        .agg(revenue=("total_revenue", "sum"), qty=("transaction_qty", "sum"))
    )
    product_cube["revenue"] = product_cube["revenue"].round(2)

    payload = {
        "meta": {
            "date_min": str(tx["transaction_date"].min()),
            "date_max": str(tx["transaction_date"].max()),
            "stores": sorted(tx["store_location"].unique().tolist()),
            "categories": sorted(tx["product_category"].unique().tolist()),
            "total_rows": int(len(tx)),
        },
        "daily_cube": daily_cube.to_dict(orient="records"),
        "hourly_cube": hourly_cube.to_dict(orient="records"),
        "product_cube": product_cube.to_dict(orient="records"),
        "daily_overall": daily[["date", "total_revenue", "total_qty", "total_transactions"]].to_dict(orient="records"),
        "metrics_rev": metrics_rev.to_dict(orient="records"),
        "metrics_qty": metrics_qty.to_dict(orient="records"),
        "test_comp": test_comp.to_dict(orient="records"),
        "future_rev": future_rev.to_dict(orient="records"),
        "future_qty": future_qty.to_dict(orient="records"),
        "forecast_store": forecast_store.to_dict(orient="records"),
        "forecast_cat": forecast_cat.to_dict(orient="records"),
        "store_sum": store_sum.to_dict(orient="records"),
        "cat_reorder": cat_reorder.fillna("").to_dict(orient="records"),
    }

    out_path = WEB_DATA_DIR / "dashboard_data.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))

    size_kb = out_path.stat().st_size / 1024
    print(f"Exported {out_path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
