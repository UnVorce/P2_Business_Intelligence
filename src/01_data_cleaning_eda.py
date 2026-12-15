"""
01_data_cleaning_eda.py
-----------------------
Data cleaning, validation, feature engineering, and time-series aggregation
for Coffee Shop Sales dataset (Proyek 2 - Business Intelligence 2026).
"""

from pathlib import Path
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_PATH = BASE_DIR / "data" / "raw" / "Coffee_Shop_Sales.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def load_and_clean_data(raw_path: Path) -> tuple[pd.DataFrame, dict]:
    """Load raw CSV, validate schema/types, clean anomalies, and engineer features."""
    df_raw = pd.read_csv(raw_path)
    audit = {
        "raw_rows": int(len(df_raw)),
        "raw_cols": int(df_raw.shape[1]),
        "missing_values_total": int(df_raw.isnull().sum().sum()),
        "exact_duplicates": int(df_raw.duplicated().sum()),
        "duplicate_transaction_ids": int(df_raw["transaction_id"].duplicated().sum()),
    }

    df = df_raw.copy()

    # Standardize string columns (strip extra whitespace; .str keeps NaN as NaN, not "nan")
    str_cols = ["store_location", "product_category", "product_type", "product_detail"]
    for col in str_cols:
        df[col] = df[col].str.strip()

    # Parse date and time (rows with unparseable dates go to the audit instead of crashing the pipeline)
    parsed_dates = pd.to_datetime(df["transaction_date"], format="%d-%m-%Y", errors="coerce")
    audit["invalid_dates"] = int(parsed_dates.isna().sum())
    df["transaction_date"] = parsed_dates
    df = df[df["transaction_date"].notna()].copy()

    df["transaction_datetime"] = pd.to_datetime(
        df["transaction_date"].dt.strftime("%Y-%m-%d") + " " + df["transaction_time"].astype(str)
    )

    # Validate positive quantity and unit_price
    invalid_qty = int((df["transaction_qty"] <= 0).sum())
    invalid_price = int((df["unit_price"] <= 0).sum())
    audit["invalid_qty_rows"] = invalid_qty
    audit["invalid_price_rows"] = invalid_price

    df = df[(df["transaction_qty"] > 0) & (df["unit_price"] > 0)].copy()

    # Feature engineering
    df["total_revenue"] = (df["transaction_qty"] * df["unit_price"]).round(2)
    df["year_month"] = df["transaction_date"].dt.to_period("M").astype(str)
    df["month_num"] = df["transaction_date"].dt.month
    df["day_of_week"] = df["transaction_date"].dt.day_of_week  # 0=Mon, 6=Sun
    df["day_name"] = df["transaction_date"].dt.day_name()
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
    df["hour"] = df["transaction_datetime"].dt.hour

    # Time of day bucket (bin edges aligned with labels; 00-05 & 22-23 now have their own buckets)
    df["time_of_day"] = pd.cut(
        df["hour"],
        bins=[-1, 5, 10, 14, 17, 21, 23],
        labels=["Late Night (00-05)", "Morning (06-10)", "Midday (11-14)", "Afternoon (15-17)", "Evening (18-21)", "Night (22-23)"],
    ).astype(str)

    audit["clean_rows"] = int(len(df))
    audit["clean_cols"] = int(df.shape[1])
    audit["date_min"] = df["transaction_date"].min().strftime("%Y-%m-%d")
    audit["date_max"] = df["transaction_date"].max().strftime("%Y-%m-%d")
    audit["n_days"] = int(df["transaction_date"].nunique())
    audit["total_revenue"] = float(df["total_revenue"].sum().round(2))
    audit["total_qty"] = int(df["transaction_qty"].sum())

    return df, audit


def build_daily_overall(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate transactions to daily level and ensure continuous date index."""
    daily = (
        df.groupby("transaction_date", as_index=False)
        .agg(
            total_revenue=("total_revenue", "sum"),
            total_qty=("transaction_qty", "sum"),
            total_transactions=("transaction_id", "nunique"),
            unique_products=("product_id", "nunique"),
        )
        .rename(columns={"transaction_date": "date"})
        .sort_values("date")
    )

    # Reindex to guarantee no missing calendar dates
    full_range = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    daily = daily.set_index("date").reindex(full_range).fillna(0.0).rename_axis("date").reset_index()

    daily["avg_order_value"] = np.where(
        daily["total_transactions"] > 0,
        daily["total_revenue"] / daily["total_transactions"],
        0.0,
    ).round(2)
    daily["day_of_week"] = daily["date"].dt.day_of_week
    daily["day_name"] = daily["date"].dt.day_name()
    daily["is_weekend"] = (daily["day_of_week"] >= 5).astype(int)
    daily["month"] = daily["date"].dt.month
    daily["day_of_month"] = daily["date"].dt.day
    daily["week_of_year"] = daily["date"].dt.isocalendar().week.astype(int)
    return daily


def build_daily_grouped(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Aggregate transactions to daily level per group (store_location or product_category)."""
    grouped = (
        df.groupby(["transaction_date", group_col], as_index=False)
        .agg(
            total_revenue=("total_revenue", "sum"),
            total_qty=("transaction_qty", "sum"),
            total_transactions=("transaction_id", "nunique"),
        )
        .rename(columns={"transaction_date": "date"})
        .sort_values(["date", group_col])
    )
    grouped["avg_order_value"] = (grouped["total_revenue"] / grouped["total_transactions"]).round(2)
    return grouped


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df_clean, audit = load_and_clean_data(RAW_PATH)

    daily_overall = build_daily_overall(df_clean)
    daily_store = build_daily_grouped(df_clean, "store_location")
    daily_category = build_daily_grouped(df_clean, "product_category")

    df_clean.to_csv(PROCESSED_DIR / "cleaned_transactions.csv", index=False)
    daily_overall.to_csv(PROCESSED_DIR / "daily_sales_overall.csv", index=False)
    daily_store.to_csv(PROCESSED_DIR / "daily_sales_by_store.csv", index=False)
    daily_category.to_csv(PROCESSED_DIR / "daily_sales_by_category.csv", index=False)

    audit_df = pd.DataFrame([audit])
    audit_df.to_csv(PROCESSED_DIR / "data_quality_audit.csv", index=False)

    print("=== DATA QUALITY AUDIT ===")
    for k, v in audit.items():
        print(f"  {k}: {v}")
    print("\nSaved processed files to:", PROCESSED_DIR)


if __name__ == "__main__":
    main()
