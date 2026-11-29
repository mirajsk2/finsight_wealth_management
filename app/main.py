"""FinSight API server.

Serves the data pipeline's artifacts (quality report, CSVs, previews) over
HTTP. The pipeline itself runs as a subprocess (Node); this server adds no
financial logic and no live market data. Interactive docs are available at
``/docs``.
"""

import csv
import json
import re
import shutil
import subprocess
from datetime import datetime
from itertools import islice
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, get_settings
from app.routers import analytics as analytics_router
from app.routers import ml_model as ml_model_router
from app.routers import risk as risk_router

SETTINGS = get_settings()
DATA_DIR: Path = SETTINGS.data_dir
REPORT_MD = DATA_DIR / "reports" / "data_quality_report.md"
REPORT_JSON = DATA_DIR / "reports" / "data_quality_report.json"
BUCKETS = ("raw", "validated", "processed", "quarantined")
CSV_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.csv$")

app = FastAPI(
    title="FinSight API",
    version="0.1.0",
    description=(
        "HTTP access to FinSight data-pipeline artifacts (quality report, CSVs, "
        "previews) plus Phase 1 analytics: portfolio performance, market-signal "
        "summaries, risk assessment / asset allocation, and a chronological "
        "BUY/HOLD/SELL model with explanations. This is an analytical prototype, "
        "not financial advice."
    ),
)

# Phase 1 analytics, risk, and ML routers.
app.include_router(analytics_router.router)
app.include_router(risk_router.router)
app.include_router(ml_model_router.router)


def _csv_path(bucket: str, filename: str) -> Path:
    if bucket not in BUCKETS:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown dataset bucket '{bucket}'. Valid: {', '.join(BUCKETS)}.",
        )
    if not CSV_NAME_RE.match(filename):
        raise HTTPException(status_code=400, detail="Invalid file name; expected a plain .csv file name.")
    target_dir = DATA_DIR / bucket
    path = target_dir / filename
    # Defense in depth: ensure the resolved path stays inside the bucket directory.
    if path.resolve().parent != target_dir.resolve():
        raise HTTPException(status_code=400, detail="Invalid file name.")
    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"'{bucket}/{filename}' not found. Run the pipeline first (POST /api/pipeline/run).",
        )
    return path


def _count_rows(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as f:
        return max(sum(1 for _ in csv.reader(f)) - 1, 0)


@app.get("/health", tags=["meta"])
def health() -> dict[str, Any]:
    generated_at = None
    if REPORT_JSON.is_file():
        generated_at = json.loads(REPORT_JSON.read_text(encoding="utf-8")).get("generated_at")
    return {
        "status": "ok",
        "environment": SETTINGS.app_env,
        "pipeline_artifacts_present": REPORT_JSON.is_file(),
        "report_generated_at": generated_at,
    }


@app.get("/api/report", response_class=PlainTextResponse, tags=["report"])
def report_markdown() -> str:
    """Latest data quality report (Markdown)."""
    if not REPORT_MD.is_file():
        raise HTTPException(status_code=404, detail="Report not found. Run POST /api/pipeline/run first.")
    return REPORT_MD.read_text(encoding="utf-8")


@app.get("/api/report.json", tags=["report"])
def report_json() -> dict[str, Any]:
    """Latest data quality report (machine-readable JSON)."""
    if not REPORT_JSON.is_file():
        raise HTTPException(status_code=404, detail="Report not found. Run POST /api/pipeline/run first.")
    return json.loads(REPORT_JSON.read_text(encoding="utf-8"))


@app.get("/api/datasets", tags=["datasets"])
def datasets() -> dict[str, Any]:
    """List available CSV artifacts, grouped by bucket, with row counts."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for bucket in BUCKETS:
        bucket_dir = DATA_DIR / bucket
        files: list[dict[str, Any]] = []
        if bucket_dir.is_dir():
            for path in sorted(bucket_dir.iterdir()):
                if path.is_file() and path.suffix == ".csv":
                    stat = path.stat()
                    files.append(
                        {
                            "filename": path.name,
                            "rows": _count_rows(path),
                            "bytes": stat.st_size,
                            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        }
                    )
        grouped[bucket] = files
    return {"buckets": grouped}


@app.get("/api/datasets/{bucket}/{filename}", tags=["datasets"])
def dataset_csv(bucket: str, filename: str) -> FileResponse:
    """Download a pipeline CSV artifact as a text/csv attachment."""
    return FileResponse(_csv_path(bucket, filename), media_type="text/csv", filename=filename)


@app.get("/api/preview/{bucket}/{filename}", tags=["datasets"])
def csv_preview(
    bucket: str, filename: str, limit: int = Query(default=50, ge=1, le=500)
) -> dict[str, Any]:
    """Preview the first N rows of a CSV artifact as JSON objects."""
    path = _csv_path(bucket, filename)
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            raise HTTPException(status_code=404, detail="File is empty.")
        rows = [dict(zip(header, row)) for row in islice(reader, limit)]
    return {
        "bucket": bucket,
        "filename": filename,
        "columns": header,
        "rows_returned": len(rows),
        "rows": rows,
    }


@app.post("/api/pipeline/run", tags=["pipeline"])
def run_pipeline() -> dict[str, Any]:
    """Re-run the Node data pipeline and return the refreshed report."""
    if shutil.which("node") is None:
        raise HTTPException(status_code=500, detail="node not found on PATH; cannot run the pipeline.")
    try:
        proc = subprocess.run(
            ["node", "scripts/pipeline.mjs"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Pipeline run timed out.")
    if proc.returncode != 0:
        raise HTTPException(status_code=500, detail=f"Pipeline failed:\n{proc.stderr or proc.stdout}")
    return {"success": True, "output": proc.stdout.strip(), "report": report_json()}


# Serve the static frontend at "/". The built React app (ui/dist) is preferred
# when present; otherwise fall back to the zero-build vanilla dashboard.
# Registered last so the API routes above (including /docs, /openapi.json)
# keep priority.
_UI_DIST = PROJECT_ROOT / "ui" / "dist"
_STATIC_DIR = _UI_DIST if (_UI_DIST / "index.html").is_file() else Path(__file__).resolve().parent / "static"
app.mount(
    "/",
    StaticFiles(directory=_STATIC_DIR, html=True),
    name="static",
)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=SETTINGS.api_host,
        port=SETTINGS.api_port,
        reload=(SETTINGS.app_env == "development"),
    )
