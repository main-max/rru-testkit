"""配置模型校验用例。"""

import pytest
from pydantic import ValidationError

from rru_testkit.config import Bandwidth, RruModel
from rru_testkit.config import TestConfig as Config


def test_load_example_config(example_config: Config) -> None:
    assert len(example_config.models) == 2
    high = example_config.models[0]
    assert high.name == "RRU-3.5G-H"
    assert [b.name for b in high.bands] == ["n78", "n41"]
    assert Bandwidth.BW100 in high.bands[0].bandwidths


@pytest.mark.parametrize("bw", [5, 10, 15, 20, 40, 60, 80, 100])
def test_valid_bandwidth(bw: int) -> None:
    assert Bandwidth(bw) == bw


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
