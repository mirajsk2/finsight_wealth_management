from __future__ import annotations
import argparse
import json
import logging
from pathlib import Path
import pandas as pd
from .data_ingestion import ingest
from .data_validation import validate
from .preprocessing import process_prices, process_signals


def run(input_dir: Path, output_dir: Path) -> dict:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for folder in ("validated", "processed", "quarantined", "reports"):
        (output_dir / folder).mkdir(parents=True, exist_ok=True)
    frames = ingest(input_dir, output_dir)
    reports = {name: validate(name, frame) for name, frame in frames.items()}
    for name, frame in frames.items():
        frame.to_csv(output_dir / "validated" / f"{name}.csv", index=False)
    process_prices(frames["portfolio_prices"]).to_csv(output_dir / "processed" / "portfolio_features.csv", index=False)
    process_signals(frames["market_signals"]).to_csv(output_dir / "processed" / "market_signals.csv", index=False)
    (output_dir / "reports" / "data_quality_report.json").write_text(json.dumps(reports, indent=2, default=str), encoding="utf-8")
    logging.info("Pipeline complete: %s", json.dumps({k: v["rows"] for k, v in reports.items()}))
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=Path.cwd())
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    run(args.input_dir, args.output_dir)
