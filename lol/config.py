import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATCHES = os.environ.get("LOL_MATCHES", str(ROOT / "data" / "matches"))
REPORTS = os.environ.get("LOL_REPORTS", str(ROOT / "data" / "reports"))
MODELS = Path(os.environ.get("LOL_MODELS", ROOT / "models"))
ASSETS = ROOT / "assets"

SEED = 42
TEST_SHARE = 0.2
MIN_MATCHES = 500

BLUE_COLOR = "#1e6fd9"
RED_COLOR = "#d13447"
