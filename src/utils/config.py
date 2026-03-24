from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]


def load_environment(env_path: str | None = None) -> None:
    """Load .env values before using external integrations."""
    target = Path(env_path) if env_path else BASE_DIR / ".env"
    load_dotenv(dotenv_path=target, override=False)


def load_config(config_path: str | Path = BASE_DIR / "configs" / "config.yaml") -> dict[str, Any]:
    """Read YAML config once and share across modules."""
    with Path(config_path).open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)
