"""配置模型：机型、频段、带宽与限值的校验。"""

from __future__ import annotations

from enum import IntEnum
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator


class Bandwidth(IntEnum):
    """3GPP 信道带宽，单位 MHz。"""

    BW5 = 5
    BW10 = 10
    BW15 = 15
    BW20 = 20
    BW40 = 40
    BW60 = 60
    BW80 = 80
    BW100 = 100


class Limit(BaseModel):
    """单项指标限值，必须可追溯到 3GPP 规范表号。"""

    metric: str = Field(min_length=1)
    value: float
    unit: Literal["dBm", "dB", "dBc", "%", "MHz"]
    condition: str = Field(default="", description="适用测试条件：频段/带宽/基站等级/波形等")
    spec_ref: str = Field(min_length=1, description="限值出处，如 TS 36.104 Table 6.6.2.1-2")


class Band(BaseModel):
    """频段及其支持的信道带宽。"""

    name: str = Field(pattern=r"^n\d{1,3}$")
    dl_mhz: tuple[float, float]
    bandwidths: list[Bandwidth] = Field(min_length=1)

    @field_validator("dl_mhz")
    @classmethod
    def check_range(cls, v: tuple[float, float]) -> tuple[float, float]:
        low, high = v
        if low <= 0 or high <= low:
            raise ValueError(f"频段范围非法: {low} - {high} MHz")
        return v


class RruModel(BaseModel):
    """RRU 机型配置。"""

    name: str = Field(min_length=1)
    power_class: Literal["low", "medium", "high"]
    bands: list[Band] = Field(min_length=1)
    limits: list[Limit] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_unique_bands(self) -> RruModel:
        names = [b.name for b in self.bands]
        if len(names) != len(set(names)):
            raise ValueError(f"机型 {self.name} 存在重复频段: {names}")
        return self


class TestConfig(BaseModel):
    """测试配置根对象。"""

    schema_version: int = 1
    models: list[RruModel] = Field(min_length=1)

    @model_validator(mode="after")
    def check_unique_models(self) -> TestConfig:
        names = [m.name for m in self.models]
        if len(names) != len(set(names)):
            raise ValueError(f"存在重名机型: {names}")
        return self


def load_config(path: str | Path) -> TestConfig:
    """读取 YAML 配置并校验。"""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"配置文件根节点必须是映射: {path}")
    return TestConfig.model_validate(raw)
