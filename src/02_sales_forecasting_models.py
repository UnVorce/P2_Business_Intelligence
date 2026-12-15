"""
02_sales_forecasting_models.py
------------------------------
Robust multi-model Sales & Demand Forecasting pipeline for Coffee Shop Sales.
Includes:
1. Strict out-of-time 30-day holdout test (June 2023) with zero leakage
2. Walk-forward TimeSeriesSplit cross-validation (3 folds x 14 days)
3. 6 diverse models:
   - Seasonal Naive (7-day)
   - Holt-Winters Exponential Smoothing
   - SARIMAX (weekly seasonality)
   - Ridge Regression (calendar + lag + rolling features, recursive)
   - LightGBM Regressor (calendar + lag + rolling features, recursive)
   - Weighted Ensemble (top statistical + ML models)
4. 30-day forward forecast (July 2023) with 80% & 95% prediction intervals
5. Store-level and Category-level forecasts + Safety Stock / Reorder recommendations
"""

import os
os.environ["LOKY_MAX_CPU_COUNT"] = "4"

from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from lightgbm import LGBMRegressor

BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
TEST_DAYS = 30
FORECAST_HORIZON = 30

# --- Konfigurasi inventori & interval (ubah di sini, bukan di dalam fungsi) ---
LEAD_TIME_DAYS = 2          # asumsi waktu tunggu suplier (hari)
Z_SERVICE_LEVEL = 1.645     # service level 95% untuk safety stock
Z_PI_80 = 1.2816            # multiplier prediction interval 80%
Z_PI_95 = 1.9600            # multiplier prediction interval 95%
PI_HORIZON_GROWTH = 0.015   # laju pelebaran prediction interval per hari horizon

# BOM (bill of materials) estimasi kebutuhan bahan per 1 unit menu terjual.
# Asumsi edukatif studi kasus coffee shop; di SaaS Proyek 1 angka ini diganti resep bahan asli per menu.
CATEGORY_BOM = {
    "Coffee": {"biji_kopi_gr": 18.0, "susu_ml": 60.0},
    "Tea": {"teh_sedeng_gr": 3.0},
    "Bakery": {"kue_pastry_pcs": 1.0},
    "Drinking Chocolate": {"bubuk_coklat_gr": 25.0, "susu_ml": 150.0},
    "Flavours": {"sirup_perisa_ml": 10.0},
}


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    err = y_true - y_pred
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    wape = float(np.sum(np.abs(err)) / np.sum(np.abs(y_true)) * 100.0)
    mape = float(np.mean(np.abs(err) / np.maximum(np.abs(y_true), 1e-8)) * 100.0)
    return {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "WAPE_pct": round(wape, 2), "MAPE_pct": round(mape, 2)}


def make_calendar_features(dates: pd.Series, start_date: pd.Timestamp) -> pd.DataFrame:
    dt = pd.to_datetime(dates)
    t = (dt - start_date).dt.days.astype(float)
    dow = dt.dt.day_of_week
    dom = dt.dt.day
    df_feat = pd.DataFrame(index=dates.index)
    df_feat["t"] = t
    df_feat["is_weekend"] = (dow >= 5).astype(float)
    df_feat["dow_sin"] = np.sin(2 * np.pi * dow / 7.0)
    df_feat["dow_cos"] = np.cos(2 * np.pi * dow / 7.0)
    df_feat["dow_sin2"] = np.sin(4 * np.pi * dow / 7.0)
    df_feat["dow_cos2"] = np.cos(4 * np.pi * dow / 7.0)
    df_feat["dom_sin"] = np.sin(2 * np.pi * dom / 30.5)
    df_feat["dom_cos"] = np.cos(2 * np.pi * dom / 30.5)
    df_feat["is_month_start"] = dt.dt.is_month_start.astype(float)
    df_feat["is_month_end"] = dt.dt.is_month_end.astype(float)
    return df_feat


def build_ml_training_frame(series: pd.Series) -> pd.DataFrame:
    """Build supervised lag + rolling + calendar features strictly from past values."""
    df = pd.DataFrame({"date": series.index, "y": series.values})
    cal = make_calendar_features(df["date"], series.index.min())
    df = pd.concat([df, cal], axis=1)
    for lag in [1, 2, 3, 7, 14]:
        df[f"lag_{lag}"] = df["y"].shift(lag)
    df["roll_mean_7"] = df["y"].shift(1).rolling(7).mean()
    df["roll_std_7"] = df["y"].shift(1).rolling(7).std()
    df["roll_mean_14"] = df["y"].shift(1).rolling(14).mean()
    return df.dropna().reset_index(drop=True)


def recursive_ml_forecast(model, history: pd.Series, horizon: int) -> np.ndarray:
    """Forecast `horizon` steps ahead recursively without any future leakage."""
    start_date = history.index.min()
    buf = history.copy().astype(float)  # float agar assignment prediksi float tidak menabrak dtype int (pandas 3)
    preds = []
    for step in range(1, horizon + 1):
        next_date = history.index.max() + pd.Timedelta(days=step)
        cal = make_calendar_features(pd.Series([next_date]), start_date).iloc[0].to_dict()
        row = dict(cal)
        for lag in [1, 2, 3, 7, 14]:
            row[f"lag_{lag}"] = float(buf.iloc[-lag])
        row["roll_mean_7"] = float(buf.iloc[-7:].mean())
        row["roll_std_7"] = float(buf.iloc[-7:].std(ddof=1))
        row["roll_mean_14"] = float(buf.iloc[-14:].mean())

        X_step = pd.DataFrame([row])
        y_hat = max(0.0, float(model.predict(X_step)[0]))
        preds.append(y_hat)
        buf.loc[next_date] = y_hat
    return np.array(preds)


def fit_predict_seasonal_naive(train: pd.Series, horizon: int) -> np.ndarray:
    last_week = train.iloc[-7:].values
    reps = int(np.ceil(horizon / 7))
    return np.tile(last_week, reps)[:horizon]


def fit_predict_holt_winters(train: pd.Series, horizon: int) -> np.ndarray:
    model = ExponentialSmoothing(
        train.values,
        trend="add",
        seasonal="add",
        seasonal_periods=7,
        damped_trend=True,
    ).fit(optimized=True)
    return np.maximum(0.0, model.forecast(horizon))


def fit_predict_sarimax(train: pd.Series, horizon: int) -> np.ndarray:
    best_aic = np.inf
    best_fit = None
    candidates = [
        ((1, 1, 1), (1, 1, 1, 7)),
        ((0, 1, 1), (0, 1, 1, 7)),
        ((1, 1, 0), (1, 1, 0, 7)),
    ]
    for order, s_order in candidates:
        try:
            fit = SARIMAX(
                train.values,
                order=order,
                seasonal_order=s_order,
                enforce_stationarity=False,
                enforce_invertibility=False,
            ).fit(disp=False)
            if fit.aic < best_aic:
                best_aic = fit.aic
                best_fit = fit
        except Exception as e:
            print(f"[SARIMAX] kandidat {order}x{s_order} gagal difit: {e}")
            continue
    if best_fit is None:
        print("[SARIMAX] semua kandidat gagal -> fallback ke Seasonal Naive (7d)")
        return fit_predict_seasonal_naive(train, horizon)
    return np.maximum(0.0, best_fit.forecast(steps=horizon))


def fit_predict_ridge(train: pd.Series, horizon: int) -> np.ndarray:
    df_tr = build_ml_training_frame(train)
    feature_cols = [c for c in df_tr.columns if c not in ("date", "y")]
    pipe = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    pipe.fit(df_tr[feature_cols], df_tr["y"])
    return recursive_ml_forecast(pipe, train, horizon)


def fit_predict_lgbm(train: pd.Series, horizon: int) -> np.ndarray:
    df_tr = build_ml_training_frame(train)
    feature_cols = [c for c in df_tr.columns if c not in ("date", "y")]
    model = LGBMRegressor(
        n_estimators=200,
        learning_rate=0.05,
        num_leaves=15,
        min_child_samples=5,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=42,
        n_jobs=1,
        verbose=-1,
    )
    model.fit(df_tr[feature_cols], df_tr["y"])
    return recursive_ml_forecast(model, train, horizon)


MODEL_FUNCS = {
    "Seasonal Naive (7d)": fit_predict_seasonal_naive,
    "Holt-Winters (ETS)": fit_predict_holt_winters,
    "SARIMAX (Weekly)": fit_predict_sarimax,
    "Ridge Regression": fit_predict_ridge,
    "LightGBM Regressor": fit_predict_lgbm,
}


def walk_forward_cv(series: pd.Series, n_folds: int = 3, val_days: int = 14) -> pd.DataFrame:
    """Expanding-window walk-forward CV on the training portion."""
    rows = []
    n = len(series)
    for fold in range(n_folds):
        val_end = n - (n_folds - 1 - fold) * val_days
        val_start = val_end - val_days
        tr = series.iloc[:val_start]
        va = series.iloc[val_start:val_end]
        for name, fn in MODEL_FUNCS.items():
            pred = fn(tr, len(va))
            m = compute_metrics(va.values, pred)
            m["Model"] = name
            m["Fold"] = fold + 1
            rows.append(m)
    cv_df = pd.DataFrame(rows)
    return (
        cv_df.groupby("Model", as_index=False)[["MAE", "RMSE", "WAPE_pct"]]
        .mean()
        .rename(columns={"MAE": "CV_MAE", "RMSE": "CV_RMSE", "WAPE_pct": "CV_WAPE_pct"})
        .round(2)
    )


def run_forecasting_pipeline(daily_df: pd.DataFrame, target_col: str = "total_revenue"):
    ts = daily_df.set_index("date")[target_col].asfreq("D")
    train = ts.iloc[:-TEST_DAYS]
    test = ts.iloc[-TEST_DAYS:]

    # 1. Walk-forward CV on train
    cv_summary = walk_forward_cv(train, n_folds=3, val_days=14)

    # 2. Holdout Test Evaluation (June 2023)
    test_preds = {}
    metrics_rows = []
    for name, fn in MODEL_FUNCS.items():
        pred = fn(train, len(test))
        test_preds[name] = pred
        m = compute_metrics(test.values, pred)
        m["Model"] = name
        metrics_rows.append(m)

    # 3. Build Robust Ensemble from top 3 models by CV_WAPE
    cv_sorted = cv_summary.sort_values("CV_WAPE_pct")
    top3_names = list(cv_sorted["Model"].head(3))
    inv_err = 1.0 / cv_sorted.set_index("Model").loc[top3_names, "CV_WAPE_pct"].values
    weights = inv_err / inv_err.sum()

    ens_test_pred = np.zeros(len(test))
    for w, m_name in zip(weights, top3_names):
        ens_test_pred += w * test_preds[m_name]
    test_preds["Robust Ensemble (Top-3)"] = ens_test_pred
    ens_m = compute_metrics(test.values, ens_test_pred)
    ens_m["Model"] = "Robust Ensemble (Top-3)"
    metrics_rows.append(ens_m)

    metrics_df = pd.DataFrame(metrics_rows).merge(cv_summary, on="Model", how="left")
    # Ensemble CV estimate as weighted avg of top 3 CV
    ens_cv = {
        "CV_MAE": round(float(np.sum(weights * cv_sorted.set_index("Model").loc[top3_names, "CV_MAE"].values)), 2),
        "CV_RMSE": round(float(np.sum(weights * cv_sorted.set_index("Model").loc[top3_names, "CV_RMSE"].values)), 2),
        "CV_WAPE_pct": round(float(np.sum(weights * cv_sorted.set_index("Model").loc[top3_names, "CV_WAPE_pct"].values)), 2),
    }
    for col, val in ens_cv.items():
        metrics_df.loc[metrics_df["Model"] == "Robust Ensemble (Top-3)", col] = val

    metrics_df = metrics_df[
        ["Model", "MAE", "RMSE", "WAPE_pct", "MAPE_pct", "CV_MAE", "CV_RMSE", "CV_WAPE_pct"]
    ].sort_values("WAPE_pct")

    # Select champion on walk-forward CV WAPE — holdout test stays untouched for reporting only
    # (menghindari winner's curse: model & PI tidak dipilih berdasarkan data yang juga menilainya)
    best_model_name = metrics_df.sort_values("CV_WAPE_pct").iloc[0]["Model"]

    # 4. Build test comparison dataframe
    test_comp = pd.DataFrame({"date": test.index, "actual": test.values})
    for name, pred in test_preds.items():
        test_comp[name] = np.round(pred, 2)

    # 5. Retrain on FULL 181 days and forecast next 30 days (July 2023)
    future_dates = pd.date_range(ts.index.max() + pd.Timedelta(days=1), periods=FORECAST_HORIZON, freq="D")
    if best_model_name == "Robust Ensemble (Top-3)":
        future_pred = np.zeros(FORECAST_HORIZON)
        for w, m_name in zip(weights, top3_names):
            future_pred += w * MODEL_FUNCS[m_name](ts, FORECAST_HORIZON)
    else:
        future_pred = MODEL_FUNCS[best_model_name](ts, FORECAST_HORIZON)

    # Prediction intervals from holdout residuals
    best_residuals = test.values - test_preds[best_model_name]
    resid_std = float(np.std(best_residuals, ddof=1))
    # Slight horizon uncertainty growth: sqrt(1 + PI_HORIZON_GROWTH * h)
    horizon_scale = np.sqrt(1.0 + PI_HORIZON_GROWTH * np.arange(FORECAST_HORIZON))

    future_df = pd.DataFrame({
        "date": future_dates,
        "forecast": np.round(future_pred, 2),
        "lower_80": np.round(np.maximum(0.0, future_pred - Z_PI_80 * resid_std * horizon_scale), 2),
        "upper_80": np.round(future_pred + Z_PI_80 * resid_std * horizon_scale, 2),
        "lower_95": np.round(np.maximum(0.0, future_pred - Z_PI_95 * resid_std * horizon_scale), 2),
        "upper_95": np.round(future_pred + Z_PI_95 * resid_std * horizon_scale, 2),
        "model_used": best_model_name,
    })

    return metrics_df, test_comp, future_df, top3_names, weights


def forecast_subseries(df_grouped: pd.DataFrame, group_col: str, target_col: str = "total_qty") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Forecast next 30 days for each store or top category and compute safety stock & reorder points."""
    future_rows = []
    summary_rows = []

    top_groups = (
        df_grouped.groupby(group_col)[target_col]
        .sum()
        .sort_values(ascending=False)
        .head(5)
        .index.tolist()
    )

    for grp in top_groups:
        sub = df_grouped[df_grouped[group_col] == grp].set_index("date")[target_col].sort_index()
        full_idx = pd.date_range(sub.index.min(), sub.index.max(), freq="D")
        sub = sub.reindex(full_idx).fillna(0.0)

        # Evaluate Holt-Winters vs Ridge on last 30 days and pick best
        tr, te = sub.iloc[:-TEST_DAYS], sub.iloc[-TEST_DAYS:]
        hw_p = fit_predict_holt_winters(tr, TEST_DAYS)
        rg_p = fit_predict_ridge(tr, TEST_DAYS)
        hw_wape = compute_metrics(te.values, hw_p)["WAPE_pct"]
        rg_wape = compute_metrics(te.values, rg_p)["WAPE_pct"]

        if hw_wape <= rg_wape:
            best_fn, best_name, best_wape = fit_predict_holt_winters, "Holt-Winters (ETS)", hw_wape
            resid_std = float(np.std(te.values - hw_p, ddof=1))
        else:
            best_fn, best_name, best_wape = fit_predict_ridge, "Ridge Regression", rg_wape
            resid_std = float(np.std(te.values - rg_p, ddof=1))

        f_pred = best_fn(sub, FORECAST_HORIZON)
        f_dates = pd.date_range(sub.index.max() + pd.Timedelta(days=1), periods=FORECAST_HORIZON, freq="D")

        for d, val in zip(f_dates, f_pred):
            future_rows.append({
                "date": d,
                group_col: grp,
                f"forecast_{target_col}": round(float(val), 2),
                "model_used": best_name,
            })

        # Inventory / Reorder Point (lead time & service level lihat config di atas file)
        avg_daily_fc = float(np.mean(f_pred))
        safety_stock = Z_SERVICE_LEVEL * resid_std * np.sqrt(LEAD_TIME_DAYS)
        reorder_point = avg_daily_fc * LEAD_TIME_DAYS + safety_stock

        row = {
            group_col: grp,
            "metric_unit": "USD (revenue)" if target_col == "total_revenue" else "unit terjual",
            "best_model": best_name,
            "test_WAPE_pct": round(best_wape, 2),
            "avg_daily_hist_last30d": round(float(te.mean()), 1),
            "avg_daily_forecast_next30d": round(avg_daily_fc, 1),
            "total_forecast_30d": round(float(np.sum(f_pred)), 0),
            "recommended_safety_stock": int(np.ceil(safety_stock)),
            "recommended_reorder_point_2d_lead": int(np.ceil(reorder_point)),
        }
        # Konversi permintaan porsi -> kebutuhan bahan: ROP per bahan = ROP unit x BOM per unit
        for ing, per_unit in CATEGORY_BOM.get(grp, {}).items():
            row[f"rop_2d_lead_{ing}"] = int(np.ceil(reorder_point * per_unit))
        if best_wape > 30.0:
            row["confidence_note"] = "WAPE tinggi (data jarang) - sigma/safety stock kurang stabil"
        summary_rows.append(row)

    return pd.DataFrame(future_rows), pd.DataFrame(summary_rows)


def main() -> None:
    daily_df = pd.read_csv(PROCESSED_DIR / "daily_sales_overall.csv", parse_dates=["date"])
    daily_store = pd.read_csv(PROCESSED_DIR / "daily_sales_by_store.csv", parse_dates=["date"])
    daily_cat = pd.read_csv(PROCESSED_DIR / "daily_sales_by_category.csv", parse_dates=["date"])

    # Revenue forecasting
    rev_metrics, rev_test, rev_future, top3, weights = run_forecasting_pipeline(daily_df, "total_revenue")
    rev_metrics.to_csv(PROCESSED_DIR / "model_comparison_metrics.csv", index=False)
    rev_test.to_csv(PROCESSED_DIR / "forecast_test_actual_vs_pred.csv", index=False)
    rev_future.to_csv(PROCESSED_DIR / "forecast_future_30d.csv", index=False)

    # Quantity forecasting
    qty_metrics, qty_test, qty_future, _, _ = run_forecasting_pipeline(daily_df, "total_qty")
    qty_metrics.to_csv(PROCESSED_DIR / "model_comparison_metrics_qty.csv", index=False)
    qty_future.to_csv(PROCESSED_DIR / "forecast_future_30d_qty.csv", index=False)

    # Store-level revenue & qty forecast
    store_fc, store_summary = forecast_subseries(daily_store, "store_location", "total_revenue")
    store_fc.to_csv(PROCESSED_DIR / "forecast_by_store_30d.csv", index=False)
    store_summary.to_csv(PROCESSED_DIR / "store_forecast_summary.csv", index=False)

    # Category-level demand (qty) forecast + Reorder Point
    cat_fc, cat_summary = forecast_subseries(daily_cat, "product_category", "total_qty")
    cat_fc.to_csv(PROCESSED_DIR / "forecast_by_category_30d.csv", index=False)
    cat_summary.to_csv(PROCESSED_DIR / "category_reorder_recommendations.csv", index=False)

    print("=== REVENUE FORECASTING MODEL COMPARISON (30-Day Holdout: June 2023) ===")
    print(rev_metrics.to_string(index=False))
    print(f"\nEnsemble Top-3: {list(zip(top3, [round(float(w), 3) for w in weights]))}")
    print("\n=== QUANTITY FORECASTING MODEL COMPARISON ===")
    print(qty_metrics.to_string(index=False))
    print("\n=== CATEGORY DEMAND & REORDER POINT RECOMMENDATIONS (Lead Time = 2 Days, 95% SL, + ROP per Bahan) ===")
    print(cat_summary.to_string(index=False))


if __name__ == "__main__":
    main()
