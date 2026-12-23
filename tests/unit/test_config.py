"""Unit tests for project configuration and core environment dependencies."""

import importlib

import pytest

from behind_the_sales.config import (
    get_project_root,
    load_dataset_config,
    load_project_config,
)


def test_project_root_contains_pyproject() -> None:
    root = get_project_root()
    assert (root / "pyproject.toml").is_file()


def test_load_project_config() -> None:
    cfg = load_project_config()
    assert cfg["project"]["slug"] == "behind-the-sales"
    assert cfg["paths"]["data_raw"] == "data/raw"


def test_load_dataset_config() -> None:
    cfg = load_dataset_config()
    assert cfg["dataset"]["name"] == "UCI Online Retail II"
    assert cfg["dataset"]["sheets"] == ["Year 2009-2010", "Year 2010-2011"]


@pytest.mark.parametrize("module_name", ["duckdb", "pandas", "pyarrow", "openpyxl", "yaml"])
def test_core_dependencies_importable(module_name: str) -> None:
    module = importlib.import_module(module_name)
    assert module is not None
