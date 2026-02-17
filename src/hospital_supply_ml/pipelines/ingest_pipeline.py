import json
import shutil
from pathlib import Path
from datetime import datetime
import pandas as pd


def run_ingest(config: dict) -> None:
    print("Starting ingestion pipeline...")

    source_dir = Path(config["paths"]["source_dir"])
    staging_path = Path(config["paths"]["staging_data"])

    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory not found: {source_dir}")

    json_files = list(source_dir.glob("*.json"))
    print(f"Found {len(json_files)} JSON files in source directory.")

    # Overwrite staging
    if staging_path.exists():
        print("Overwriting existing staging directory...")
        shutil.rmtree(staging_path)

    staging_path.mkdir(parents=True, exist_ok=True)

    all_rows = []

    for file_path in json_files:
        rows = process_file(file_path)
        all_rows.extend(rows)

    if not all_rows:
        print("No rows to process.")
        return

    df = pd.DataFrame(all_rows)
    df["event_date"] = df["event_timestamp"].dt.date

    print(f"Total flattened rows: {len(df)}")
    print(df.head())

    df.to_parquet(
        staging_path,
        engine="pyarrow",
        partition_cols=["event_date"],
        index=False
    )

    print("Staging parquet written successfully.")


def process_file(file_path: Path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    servicio = data.get("servicio")
    logical_date = data.get("fecha")
    resultados = data.get("resultados", [])

    event_timestamp = extract_timestamp_from_filename(file_path.name)

    rows = []

    for item in resultados:
        row = {
            "event_timestamp": event_timestamp,
            "service": servicio,
            "logical_date": logical_date,
            "nne": item.get("nne"),
            "item": item.get("item"),
            "requested_qty": item.get("pedidos"),
            "dispatched_qty": item.get("despachados"),
            "status": item.get("estado"),
            "stock": item.get("stock"),
            "source_filename": file_path.name,
        }

        rows.append(row)

    return rows


def extract_timestamp_from_filename(filename: str) -> datetime:
    base = filename.split("_")[:2]
    timestamp_str = "_".join(base)
    return datetime.strptime(timestamp_str, "%Y-%m-%d_%H-%M-%S")
