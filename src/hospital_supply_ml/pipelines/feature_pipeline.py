from pathlib import Path
import pandas as pd


def run_feature_pipeline(config: dict) -> None:
    print("Starting feature pipeline...")

    staging_path = Path(config["paths"]["staging_data"])
    mart_path = Path(config["paths"]["mart_data"])

    if not staging_path.exists():
        raise FileNotFoundError("Staging data not found. Run ingest first.")

    # Crear carpeta mart si no existe
    mart_path.mkdir(parents=True, exist_ok=True)

    print("Reading staging parquet...")
    df = pd.read_parquet(staging_path)
    
    # 🔧 Forzar dtype correcto
    df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")

    df = df.dropna(subset=["event_date"])

    # ===============================
    # 🔹 NNE NORMALIZATION (SCD handling)
    # ===============================

    mapping_path = Path(config["paths"]["metadata"]) / "nne_mapping.csv"

    if mapping_path.exists():
        mapping_df = pd.read_csv(mapping_path)

        mapping_dict = dict(zip(mapping_df["old_nne"], mapping_df["new_nne"]))

        df["nne"] = df["nne"].replace(mapping_dict)

    # 🔒 Blindaje numérico base
    df["requested_qty"] = pd.to_numeric(df["requested_qty"], errors="coerce").fillna(0)
    df["dispatched_qty"] = pd.to_numeric(df["dispatched_qty"], errors="coerce").fillna(0)


    print(f"Loaded {len(df)} event rows.")

    # ===============================
    # 🔹 SERVICE DAILY (fact table)
    # ===============================
    service_daily = (
        df.groupby(["service", "event_date"], as_index=False)
        .agg(
            total_dispatched=("dispatched_qty", "sum"),
            total_requested=("requested_qty", "sum"),
        )
        .sort_values(["service", "event_date"])
    )

    service_daily_path = mart_path / "service_daily.parquet"
    service_daily.to_parquet(service_daily_path, index=False)

    print(f"Generated {len(service_daily)} service-day rows.")

    # ===============================
    # 🔹 ITEM MASTER (dimension table)
    # ===============================
    item_master = (
        df
        .sort_values("event_timestamp")  # orden cronológico
        .groupby("nne", as_index=False)
        .last()[["nne", "item"]]
    )

    item_master_path = mart_path / "item_master.parquet"
    item_master.to_parquet(item_master_path, index=False)

    print(f"Generated {len(item_master)} item master rows.")

    # ===============================
    # 🔹 ITEM DAILY (fact table)
    # ===============================
    item_daily = (
        df.groupby(["nne", "event_date"], as_index=False)
        .agg(
            total_dispatched=("dispatched_qty", "sum"),
            total_requested=("requested_qty", "sum"),
        )
        .sort_values(["nne", "event_date"])
    )

    item_daily_path = mart_path / "item_daily.parquet"
    item_daily.to_parquet(item_daily_path, index=False)

    print(f"Generated {len(item_daily)} item-day rows.")

    # ===============================
    # 🔹 ITEM WEEKLY (fact table)
    # ===============================

    # 💣 romper category SI o SI
    item_daily["event_date"] = pd.to_datetime(
        item_daily["event_date"].astype(str),
        errors="coerce"
    )

    item_daily = item_daily.dropna(subset=["event_date"])

    item_weekly = (
        item_daily
        .groupby([
            "nne",
            pd.Grouper(key="event_date", freq="W")
        ], as_index=False)
        .agg(total_requested=("total_requested", "sum"))
        .sort_values(["nne", "event_date"])
    )

    item_weekly["total_requested"] = (
        item_weekly["total_requested"]
        .fillna(0)
        .astype("int64")
    )

    item_weekly_path = mart_path / "item_weekly.parquet"
    item_weekly.to_parquet(item_weekly_path, index=False)

    print(f"Generated {len(item_weekly)} item-week rows.")


    print("Feature pipeline completed successfully.")
