from pathlib import Path
import pandas as pd
import numpy as np


def _classify_stability(mae_pct: float) -> str:
    if mae_pct < 0.15:
        return "estable"
    if mae_pct < 0.25:
        return "moderado"
    return "volatil"


def run_forecast_pipeline(config: dict) -> None:
    print("Starting forecast pipeline...")

    forecast_cfg = config.get("forecast", {})
    horizon = forecast_cfg.get("horizon_weeks", 4)

    min_weeks = forecast_cfg.get("minimum_regular_weeks", 8)
    backtest_weeks = forecast_cfg.get("backtest_weeks", 4)

    mart_path = Path(config["paths"]["mart_data"])

    item_weekly_path = mart_path / "item_weekly.parquet"
    item_master_path = mart_path / "item_master.parquet"

    if not item_weekly_path.exists():
        raise FileNotFoundError("item_weekly.parquet not found. Run features first.")

    item_weekly = pd.read_parquet(item_weekly_path)
    item_master = pd.read_parquet(item_master_path)

    results = []

    for nne, group in item_weekly.groupby("nne"):

        group = group.sort_values("event_date")

        y = group["total_requested"]
        y_active = y[y > 0]

        # 1️⃣ Mínimo de semanas activas
        if len(y_active) < min_weeks:
            continue

        # 2️⃣ Separación regular vs refuerzo
        threshold = y_active.median()
        y_regular = y_active[y_active >= threshold]

        # 3️⃣ Mínimo de semanas regulares
        if len(y_regular) < min_weeks:
            continue

        # 4️⃣ Necesitamos suficientes semanas para backtest
        if len(y_regular) <= backtest_weeks:
            continue

        # 👇 Ahora sí existe y_regular válido
        n_weeks_regular = len(y_regular)
        weekly_std = y_regular.std()

        # ---------- FORECAST (A) ----------
        last4 = y_regular.tail(4)
        weekly_mean = last4.mean()
        weekly_p90 = np.percentile(last4, 90)

        forecast_month = weekly_mean * 4
        p90_month = weekly_p90 * 4

        # ---------- ESTABILIDAD (backtest real) ----------
        if len(y_regular) <= backtest_weeks:
            continue

        train = y_regular.iloc[:-backtest_weeks]
        test = y_regular.iloc[-backtest_weeks:]

        forecast_bt = train.tail(4).mean()
        mae = np.mean(np.abs(test - forecast_bt))
        mae_pct = mae / test.mean() if test.mean() > 0 else 0

        stability = _classify_stability(mae_pct)

        results.append({
            "nne": nne,
            "weekly_mean_regular": round(weekly_mean),
            "weekly_std_regular": round(weekly_std),
            "n_weeks_regular": n_weeks_regular,
            "forecast_month": int(round(forecast_month)),
            "p90_month": int(round(p90_month)),
            "mae_pct": round(mae_pct, 4),
            "stability": stability
        })


    forecast_df = pd.DataFrame(results)

    # Join con descripción
    forecast_df = forecast_df.merge(item_master, on="nne", how="left")

    forecast_df = forecast_df[
        [
            "nne",
            "item",
            "weekly_mean_regular",
            "weekly_std_regular",
            "n_weeks_regular",
            "forecast_month",
            "p90_month",
            "mae_pct",
            "stability",
        ]
    ]

    output_path = mart_path / "purchase_forecast.parquet"
    forecast_df.to_parquet(output_path, index=False)

    # ===============================
    # 🔹 GENERAR FORECAST WEEKLY FUTURO
    # ===============================

    future_rows = []

    for nne, group in item_weekly.groupby("nne"):

        group = group.sort_values("event_date")

        if nne not in forecast_df["nne"].values:
            continue

        active_group = group[group["total_requested"] > 0]
        last_date = active_group["event_date"].max()


        forecast_row = forecast_df[forecast_df["nne"] == nne].iloc[0]

        weekly_base = forecast_row["forecast_month"] / 4
        weekly_p90 = forecast_row["p90_month"] / 4

        for i in range(1, horizon + 1):
            future_date = last_date + pd.Timedelta(weeks=i)

            future_rows.append({
                "nne": nne,
                "event_date": future_date,
                "forecast_qty": weekly_base,
                "scenario": "base"
            })

            future_rows.append({
                "nne": nne,
                "event_date": future_date,
                "forecast_qty": weekly_p90,
                "scenario": "p90"
            })

    forecast_weekly_df = pd.DataFrame(future_rows)

    future_path = mart_path / "purchase_forecast_weekly.parquet"
    forecast_weekly_df.to_parquet(future_path, index=False)

    print(f"Generated {len(forecast_weekly_df)} future weekly forecast rows.")


    print(f"Generated {len(forecast_df)} forecast rows.")
    print("Forecast pipeline completed successfully.")
