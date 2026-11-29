from pathlib import Path
import shutil
import pandas as pd

FILES = {
    "market_signals": "finsight_market_signals.csv",
    "portfolio_prices": "finsight_portfolio_data.csv",
    "risk_profiles": "finsight_risk_profiles (1).csv",
}


def ingest(input_dir: Path, output_dir: Path) -> dict[str, pd.DataFrame]:
    raw = output_dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    frames = {}
    for name, filename in FILES.items():
        source = input_dir / filename
        if not source.is_file():
            raise FileNotFoundError(source)
        shutil.copy2(source, raw / f"{name}.csv")
        frames[name] = pd.read_csv(source)
    return frames
