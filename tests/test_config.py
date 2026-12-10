"""配置模型校验用例。"""

from pathlib import Path

import pytest
from pydantic import ValidationError

from rru_testkit.config import Bandwidth, RruModel, load_config
from rru_testkit.config import TestConfig as Config
from rru_testkit.exceptions import ConfigValidationError


def test_load_example_config(example_config: Config) -> None:
    assert len(example_config.models) == 2
    high = example_config.models[0]
    assert high.name == "RRU-3.5G-H"
    assert [b.name for b in high.bands] == ["n78", "n41"]
    assert Bandwidth.BW100 in high.bands[0].bandwidths


@pytest.mark.parametrize("bw", [5, 10, 15, 20, 40, 60, 80, 100])
def test_valid_bandwidth(bw: int) -> None:
    assert Bandwidth(bw) == bw


def test_validation_error_chain(tmp_path: Path) -> None:
    bad = tmp_path / "bad_chain.yaml"
    bad.write_text(
        "schema_version: 1\n"
        "models:\n"
        "  - name: RRU-X\n"
        "    power_class: low\n"
        "    bands:\n"
        "      - name: n78\n"
        "        dl_mhz: [3300, 3800]\n"
        "        bandwidths: [25]\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigValidationError) as excinfo:
        load_config(bad)
    assert isinstance(excinfo.value.__cause__, ValidationError)


def test_invalid_bandwidth_rejected() -> None:
    with pytest.raises(ValidationError):
        Config.model_validate(
            {
                "models": [
                    {
                        "name": "RRU-X",
                        "power_class": "low",
                        "bands": [{"name": "n78", "dl_mhz": [3300, 3800], "bandwidths": [30]}],
                    }
                ]
            }
        )


def test_duplicate_band_rejected() -> None:
    with pytest.raises(ValidationError):
        RruModel.model_validate(
            {
                "name": "RRU-X",
                "power_class": "low",
                "bands": [
                    {"name": "n78", "dl_mhz": [3300, 3800], "bandwidths": [20]},
                    {"name": "n78", "dl_mhz": [3300, 3800], "bandwidths": [40]},
                ],
            }
        )


def test_limits_are_traceable_to_spec(example_config: Config) -> None:
    """每个限值都必须带规范表号出处（完成标准：可追溯到表号）。"""
    limits = [lim for m in example_config.models for lim in m.limits]
    assert len(limits) >= 3
    for lim in limits:
        assert lim.spec_ref, f"{lim.metric} 缺少 spec_ref 表号出处"


def test_limit_without_spec_ref_rejected() -> None:
    with pytest.raises(ValidationError):
        Config.model_validate(
            {
                "models": [
                    {
                        "name": "RRU-X",
                        "power_class": "low",
                        "bands": [{"name": "n78", "dl_mhz": [3300, 3800], "bandwidths": [20]}],
                        "limits": [
                            {"metric": "aclr", "value": 45.0, "unit": "dB", "condition": "TDD"}
                        ],
                    }
                ]
            }
        )


def test_invalid_frequency_range_rejected() -> None:
    with pytest.raises(ValidationError):
        Config.model_validate(
            {
                "models": [
                    {
                        "name": "RRU-X",
                        "power_class": "low",
                        "bands": [{"name": "n78", "dl_mhz": [3800, 3300], "bandwidths": [20]}],
                    }
                ]
            }
        )


def _write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "bad.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_invalid_bandwidth_error_is_located(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        """
schema_version: 1
models:
  - name: RRU-X
    power_class: low
    bands:
      - name: n78
        dl_mhz: [3300, 3800]
        bandwidths: [25]
""",
    )
    with pytest.raises(ConfigValidationError) as exc_info:
        load_config(path)
    message = str(exc_info.value)
    assert "配置校验失败" in message
    assert "models[0].bands[0].bandwidths[0]" in message
    assert "25" in message
    assert "可选值" in message


def test_invalid_frequency_range_error_is_located(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        """
schema_version: 1
models:
  - name: RRU-X
    power_class: low
    bands:
      - name: n78
        dl_mhz: [3800, 3300]
        bandwidths: [20]
""",
    )
    with pytest.raises(ConfigValidationError) as exc_info:
        load_config(path)
    message = str(exc_info.value)
    assert "models[0].bands[0].dl_mhz" in message
    assert "频段范围非法" in message


def test_duplicate_model_names_error_is_reported(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        """
schema_version: 1
models:
  - name: RRU-X
    power_class: low
    bands:
      - name: n78
        dl_mhz: [3300, 3800]
        bandwidths: [20]
  - name: RRU-X
    power_class: high
    bands:
      - name: n41
        dl_mhz: [2496, 2690]
        bandwidths: [20]
""",
    )
    with pytest.raises(ConfigValidationError) as exc_info:
        load_config(path)
    assert "存在重名机型" in str(exc_info.value)


def test_missing_spec_ref_error_is_located(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path,
        """
schema_version: 1
models:
  - name: RRU-X
    power_class: low
    bands:
      - name: n78
        dl_mhz: [3300, 3800]
        bandwidths: [20]
    limits:
      - metric: aclr
        value: 45.0
        unit: dB
""",
    )
    with pytest.raises(ConfigValidationError) as exc_info:
        load_config(path)
    message = str(exc_info.value)
    assert "models[0].limits[0].spec_ref" in message
    assert "缺少必填字段" in message


def test_non_mapping_root_rejected(tmp_path: Path) -> None:
    path = _write_config(tmp_path, "- a\n- b\n")
    with pytest.raises(ConfigValidationError) as exc_info:
        load_config(path)
    assert "根节点必须是映射" in str(exc_info.value)
