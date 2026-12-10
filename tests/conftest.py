"""共享 fixture。"""

from pathlib import Path

import pytest

from rru_testkit.config import TestConfig, load_config

pytest_plugins = ["pytester"]

CONFIG_DIR = Path(__file__).resolve().parent.parent / "configs"


@pytest.fixture(scope="session")
def config_path() -> Path:
    return CONFIG_DIR / "example.yaml"


@pytest.fixture(scope="session")
def example_config(config_path: Path) -> TestConfig:
    return load_config(config_path)
