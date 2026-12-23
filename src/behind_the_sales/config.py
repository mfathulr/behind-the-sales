"""Project path resolution and YAML configuration helpers."""

from pathlib import Path
from typing import Any

import yaml


def get_project_root() -> Path:
    """Return the repository root directory."""
    return Path(__file__).resolve().parents[2]


def load_yaml_config(relative_path: str) -> dict[str, Any]:
    """Load a YAML configuration file relative to the repository root."""
    config_path = get_project_root() / relative_path
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data if isinstance(data, dict) else {}


def load_project_config() -> dict[str, Any]:
    """Load config/project.yaml."""
    return load_yaml_config("config/project.yaml")


def load_dataset_config() -> dict[str, Any]:
    """Load config/dataset.yaml."""
    return load_yaml_config("config/dataset.yaml")
