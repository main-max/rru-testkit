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

    def _ensure_connected(self) -> None:
        if not self._connected:
            raise InstrumentConnectionError("仪器未连接", resource=self.resource)

    def write(self, command: str) -> None:
        """下发设置类 SCPI（不带问号，无回读）。"""
        self._ensure_connected()

    def query(self, command: str) -> str:
        """发送 SCPI 并回读。未连接时抛连接异常。"""
        self._ensure_connected()
        if command == "MEAS:POW?":
            return "0.0"  # 占位回读，真实仪器返回测量值
        return ""

    def identify(self) -> str:
        """读取仪器身份（*IDN?），用于确认连到了正确设备。"""
        return self.query("*IDN?").strip()

    def error_queue(self) -> list[tuple[int, str]]:
        """读取并清空错误队列，直到 ``0,"No error"``。

        返回 ``[(code, message), ...]``，正常情况下为空列表。
        """
        errors: list[tuple[int, str]] = []
        for _ in range(100):
            code, message = self._parse_error(self.query("SYST:ERR?"))
            if code == 0:
                return errors
            errors.append((code, message))
        raise ScpiCommandError("错误队列读取次数超限", command="SYST:ERR?")

    @staticmethod
    def _parse_error(raw: str) -> tuple[int, str]:
        """解析 ``-113,"Undefined header"`` 形式的错误回读。"""
        code_text, _, rest = raw.partition(",")
        try:
            code = int(code_text.strip())
        except ValueError as exc:
            raise ScpiCommandError("错误队列回读无法解析", command="SYST:ERR?") from exc
        return code, rest.strip().strip('"')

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
