"""频谱仪驱动骨架：连接 / SCPI / 测量（阶段 B 起点，单测用 mock 隔离）。

真实环境会经 PyVISA 建立连接；这里只保留业务形状，供单测用 monkeypatch
替换 ``connect`` / ``query`` 来隔离真实仪器，验证测量逻辑可离线运行。
"""

from __future__ import annotations

from rru_testkit.exceptions import InstrumentConnectionError, ScpiCommandError


class SpectrumAnalyzer:
    """频谱仪：配置中心频率 / SPAN 后读取信道功率。"""

    def __init__(self, resource: str = "TCPIP0::192.168.1.10::inst0::INSTR") -> None:
        self.resource = resource
        self._connected = False

    def connect(self) -> None:
        """建立仪器连接。单测中会被 mock 替换，避免触碰真实仪器。"""
        self._connected = True

    def query(self, command: str) -> str:
        """发送 SCPI 并回读。未连接时抛连接异常。"""
        if not self._connected:
            raise InstrumentConnectionError("仪器未连接", resource=self.resource)
        if command == "MEAS:POW?":
            return "0.0"  # 占位回读，真实仪器返回测量值
        return ""

    def measure_channel_power(self, center_hz: float, span_hz: float) -> float:
        """配置中心频率 / SPAN 后读取信道功率，单位 dBm。"""
        self.connect()
        self.query(f"FREQ:CENT {center_hz}")
        self.query(f"FREQ:SPAN {span_hz}")
        raw = self.query("MEAS:POW?")
        try:
            return float(raw)
        except ValueError as exc:
            raise ScpiCommandError("信道功率回读非数值", command="MEAS:POW?") from exc
