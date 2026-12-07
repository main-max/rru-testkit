"""仪器驱动单测：用 monkeypatch 隔离真实仪器连接（阶段 B 起点练手）。

核心目的：不接真实仪器、不依赖 PyVISA，也能验证测量逻辑正确，
并且确认 mock 确实拦住了对真实连接的触碰。
"""

import pytest

from rru_testkit.exceptions import InstrumentConnectionError, ScpiCommandError
from rru_testkit.instrument.base import SpectrumAnalyzer


def test_measure_channel_power_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    sa = SpectrumAnalyzer(resource="TCPIP0::fake::inst0::INSTR")

    # 隔离 connect：置空，不真连仪器
    monkeypatch.setattr(sa, "connect", lambda: None)

    calls: list[str] = []

    def fake_query(command: str) -> str:
        calls.append(command)
        if command == "MEAS:POW?":
            return "-12.5"
        return ""

    # 隔离 query：用假回读替代真实仪器响应
    monkeypatch.setattr(sa, "query", fake_query)

    assert sa.measure_channel_power(3.5e9, 100e6) == pytest.approx(-12.5)
    # 业务逻辑下发的 SCPI 序列正确
    assert "FREQ:CENT 3500000000.0" in calls
    assert "FREQ:SPAN 100000000.0" in calls
    assert "MEAS:POW?" in calls
    # 关键：connect 被 mock 后，_connected 仍为 False，证明没触碰真实仪器
    assert sa._connected is False


def test_query_raises_when_not_connected() -> None:
    sa = SpectrumAnalyzer()
    sa._connected = False
    with pytest.raises(InstrumentConnectionError):
        sa.query("MEAS:POW?")


def test_measure_raises_on_non_numeric_readback(monkeypatch: pytest.MonkeyPatch) -> None:
    sa = SpectrumAnalyzer()
    monkeypatch.setattr(sa, "connect", lambda: None)
    monkeypatch.setattr(
        sa, "query", lambda command: "not-a-number" if command == "MEAS:POW?" else ""
    )
    with pytest.raises(ScpiCommandError):
        sa.measure_channel_power(3.5e9, 100e6)
