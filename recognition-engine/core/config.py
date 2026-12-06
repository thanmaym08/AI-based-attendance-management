"""Configuration loader for the Contineo Recognition Engine."""

import os
from functools import lru_cache
from typing import Any, Dict
import yaml

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_CONFIG_PATH = os.path.join(REPO_ROOT, "config", "engine_config.yaml")
DEFAULT_MODELS_DIR = os.path.join(REPO_ROOT, "models")


@lru_cache(maxsize=1)
def load_config(config_path: str = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    """Load and cache engine_config.yaml."""
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_model_path(filename: str) -> str:
    """Resolve absolute path to a model file inside models/."""
    return os.path.join(DEFAULT_MODELS_DIR, filename)
