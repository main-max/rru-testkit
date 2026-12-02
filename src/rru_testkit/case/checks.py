"""检查函数注册表：kind → 判定逻辑。

新增检查类型才需要改这里；新增用例只改 configs/cases.yaml。
"""

from __future__ import annotations

from typing import Any, Callable

CheckFn = Callable[[dict[str, Any]], Any]


def limit_pass(params: dict[str, Any]) -> bool:
    """实测值不超过限值则通过。"""
    return bool(params["measured"] <= params["limit"])


def bandwidth_supported(params: dict[str, Any]) -> bool:
    """带宽在支持列表内。"""
    return bool(params["bandwidth"] in params["supported"])


def aclr_margin(params: dict[str, Any]) -> float:
    """ACLR 余量 = 限值 - 实测。"""
    return round(float(params["limit"]) - float(params["measured"]), 2)


def dbm_to_watt(params: dict[str, Any]) -> float:
    """dBm 转瓦特，保留两位小数。"""
    return round(10 ** ((float(params["dbm"]) - 30) / 10), 2)


def freq_in_band(params: dict[str, Any]) -> bool:
    """频率是否落在频段范围内（闭区间）。"""
    low, high = params["range"]
    return bool(low <= params["freq"] <= high)


CHECKS: dict[str, CheckFn] = {
    "limit_pass": limit_pass,
    "bandwidth_supported": bandwidth_supported,
    "aclr_margin": aclr_margin,
    "dbm_to_watt": dbm_to_watt,
    "freq_in_band": freq_in_band,
}
