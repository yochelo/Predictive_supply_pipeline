
import argparse
import sys

from hospital_supply_ml.config import load_config
from hospital_supply_ml.pipelines.forecast_pipeline import run_forecast_pipeline



def main():
    parser = argparse.ArgumentParser(
        prog="hospital_supply_ml",
        description="Hospital Supply ML Pipeline CLI"
    )

    parser.add_argument(
        "command",
        choices=["ingest", "ingest_csv", "features", "forecast", "train"],
        help="Pipeline command to execute"
    )

    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to configuration file"
    )

    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"[ERROR] Failed to load config: {e}")
        sys.exit(1)

    if args.command == "ingest":
        from hospital_supply_ml.pipelines.ingest_pipeline import run_ingest
        run_ingest(config)
    
    elif args.command == "ingest_csv":
        from hospital_supply_ml.pipelines.ingest_csv_backfill import run_ingest_csv
        run_ingest_csv(config)
        
    elif args.command == "features":
        from hospital_supply_ml.pipelines.feature_pipeline import run_feature_pipeline
        run_feature_pipeline(config)

    elif args.command == "forecast":
        run_forecast_pipeline(config)

    elif args.command == "train":
        print("Training pipeline not yet implemented.")


if __name__ == "__main__":
    main()
