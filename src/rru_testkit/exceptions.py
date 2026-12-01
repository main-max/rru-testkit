"""异常分层：统一基类 + 三类子域。

category 用于区分环境问题与用例问题：
  config / instrument → 环境侧，重跑或修环境
  case                → 被测对象侧，判定失败
"""

from __future__ import annotations

from typing import Any, ClassVar


class RruTestKitError(Exception):
    """框架内所有异常的基类，携带可序列化的上下文。"""

    category: ClassVar[str] = "internal"

    def __init__(self, message: str, **context: Any) -> None:
        super().__init__(message)
        self.message = message
        self.context: dict[str, Any] = dict(context)

    def to_dict(self) -> dict[str, Any]:
        """供报告层与现场留存序列化。"""
        return {
            "type": type(self).__name__,
            "category": self.category,
            "message": self.message,
            "context": self.context,
        }

    def __str__(self) -> str:
        if not self.context:
            return self.message
        detail = ", ".join(f"{k}={v!r}" for k, v in self.context.items())
        return f"{self.message} ({detail})"


class ConfigError(RruTestKitError):
    category = "config"


class ConfigNotFoundError(ConfigError):
    pass


class ConfigValidationError(ConfigError):
    pass


class InstrumentError(RruTestKitError):
    category = "instrument"


class InstrumentConnectionError(InstrumentError):
    pass


class InstrumentTimeoutError(InstrumentError):
    def __init__(self, message: str, timeout_s: float, **context: Any) -> None:
        super().__init__(message, timeout_s=timeout_s, **context)
        self.timeout_s = timeout_s


class ScpiCommandError(InstrumentError):
    def __init__(self, message: str, command: str, **context: Any) -> None:
        super().__init__(message, command=command, **context)
        self.command = command


class CaseError(RruTestKitError):
    category = "case"


class CaseSetupError(CaseError):
    pass


class CaseAssertionError(CaseError):
    def __init__(
        self, message: str, expected: Any = None, actual: Any = None, **context: Any
    ) -> None:
        super().__init__(message, expected=expected, actual=actual, **context)
        self.expected = expected
        self.actual = actual
