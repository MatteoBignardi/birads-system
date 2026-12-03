"""Locate the canonical OpenAPI contracts in the monorepo or deployment."""
import os
from pathlib import Path


def contract_path(service: str) -> Path:
    api_dir = Path(os.environ.get("BIRADS_API_DIR", str(Path(__file__).resolve().parents[2] / "api")))
    return api_dir / f"{service}.oas.yaml"
