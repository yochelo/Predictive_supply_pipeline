from pathlib import Path
import pandas as pd
from datetime import datetime
import shutil


def extract_timestamp_from_filename(filename: str) -> datetime:
    # Example: 2025-04-07_13-16-30_u8.json
    base = filename.split("_")[:2]
    timestamp_str = "_".join(base)
    return datetime.strptime(timestamp_str, "%Y-%m-%d_%H-%M-%S")


def run_ingest_csv(config: dict) -> None:
    print("Starting CSV backfill ingestion...")

    raw_path = Path(config["paths"]["raw_data"])
    staging_path = Path(config["paths"]["staging_data"])

    csv_file = raw_path / "data2.csv"

    if not csv_file.exists():
        raise FileNotFoundError(f"CSV not found at {csv_file}")

    # Overwrite staging completely
    if staging_path.exists():
        print("Overwriting existing staging directory...")
        shutil.rmtree(staging_path)

    staging_path.mkdir(parents=True, exist_ok=True)

    # Read CSV
    df = pd.read_csv(
        csv_file,
        sep=None,
        engine="python",
        encoding="latin1"
    )

    print(f"Loaded {len(df)} raw rows from CSV.")

    # Rename columns to English
    df = df.rename(columns={
        "Source.Name": "source_filename",
        "fecha": "logical_date",
        "servicio": "service",
        "pedidos": "requested_qty",
        "despachados": "dispatched_qty",
        "estado": "status"
    })

    # Parse logical_date
    df["logical_date"] = pd.to_datetime(
        df["logical_date"],
        dayfirst=True,
        errors="coerce"
    )

    df["event_timestamp"] = df["source_filename"].apply(
        extract_timestamp_from_filename
    )

    df["event_date"] = df["event_timestamp"].dt.normalize()

    # 🔒 Blindaje datetime
    df["event_timestamp"] = pd.to_datetime(df["event_timestamp"], errors="coerce")
    df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")


    # Enforce numeric types
    df["requested_qty"] = df["requested_qty"].fillna(0).astype("int64")
    df["dispatched_qty"] = df["dispatched_qty"].fillna(0).astype("int64")
    df["stock"] = df["stock"].fillna(0).astype("int64")

    # Reorder columns
    df = df[[
        "event_timestamp",
        "event_date",
        "logical_date",
        "service",
        "nne",
        "item",
        "requested_qty",
        "dispatched_qty",
        "status",
        "stock",
        "source_filename"
    ]]

    # 🔒 Eliminar fechas inválidas
    df = df.dropna(subset=["event_date", "event_timestamp"])

    print("Writing staging parquet...")

    df.to_parquet(
        staging_path / "events.parquet",
        engine="pyarrow",
        index=False
    )

    print("CSV backfill staging written successfully.")
