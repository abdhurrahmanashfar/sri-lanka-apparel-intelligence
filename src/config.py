"""Project configuration and paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_INTERIM = ROOT / "data" / "interim"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_EXTERNAL = ROOT / "data" / "external"
DATA_METADATA = ROOT / "data" / "metadata"
DATASETS_REGISTRY = ROOT / "datasets" / "registry"
MODELS_TRAINED = ROOT / "models" / "trained"
MODELS_EVAL = ROOT / "models" / "evaluation"
REPORTS = ROOT / "reports"
DB_PATH = ROOT / "data" / "metadata" / "app.duckdb"

DEPARTMENT_NAMES = [
    "manufacturing", "quality", "supply_chain",
    "human_resources", "finance", "sustainability",
]

APP_TITLE = "Sri Lanka Apparel Intelligence Platform"