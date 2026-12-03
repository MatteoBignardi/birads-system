"""Expose the local source roots for the cross-service API suite."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for path in [ROOT / "libs", *sorted((ROOT / "services").glob("*/src"))]:
    sys.path.insert(0, str(path))
