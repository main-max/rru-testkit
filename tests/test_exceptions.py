"""异常分层用例。"""

import pytest

from rru_testkit.exceptions import (
    CaseAssertionError,
    CaseError,
    CaseSetupError,
    ConfigNotFoundError,
    ConfigValidationError,
    InstrumentConnectionError,
    InstrumentError,
    InstrumentTimeoutError,
    RruTestKitError,
    ScpiCommandError,
)


@pytest.mark.parametrize(
    ("exc_type", "category"),
    [
        (ConfigNotFoundError, "config"),
        (ConfigValidationError, "config"),
        (InstrumentConnectionError, "instrument"),
        (InstrumentTimeoutError, "instrument"),
        (ScpiCommandError, "instrument"),
        (CaseSetupError, "case"),
        (CaseAssertionError, "case"),
    ],
)
def test_subclass_category(exc_type: type[RruTestKitError], category: str) -> None:
    assert exc_type.category == category


@pytest.mark.parametrize(
    ("exc_type", "base_type"),
    [
        (ConfigNotFoundError, "config"),
        (InstrumentTimeoutError, "instrument"),
        (CaseAssertionError, "case"),
    ],
)
def test_subclass_isinstance(exc_type: type[RruTestKitError], base_type: str) -> None:
    exc = exc_type("boom", timeout_s=1.0) if base_type == "instrument" else exc_type("boom")
    if base_type == "config":
        assert isinstance(exc, ConfigNotFoundError)
    elif base_type == "instrument":
        assert isinstance(exc, InstrumentError)
    else:
        assert isinstance(exc, CaseError)


def test_to_dict_contains_all_fields() -> None:
    exc = ScpiCommandError("设置失败", command=":FREQ:CENT 3500MHz", instrument="FSW-01")
    data = exc.to_dict()
    assert data["type"] == "ScpiCommandError"
    assert data["category"] == "instrument"
    assert data["message"] == "设置失败"
    assert data["context"]["command"] == ":FREQ:CENT 3500MHz"
    assert data["context"]["instrument"] == "FSW-01"


def test_str_without_context() -> None:
    assert str(RruTestKitError("纯消息")) == "纯消息"


def test_str_with_context() -> None:
    exc = CaseSetupError("前置条件不满足", case="aclr_n78")
    assert str(exc) == "前置条件不满足 (case='aclr_n78')"


def test_timeout_field() -> None:
    exc = InstrumentTimeoutError("读取超时", timeout_s=5.0, instrument="FSW-01")
    assert exc.timeout_s == 5.0
    assert exc.context["timeout_s"] == 5.0


def test_assertion_fields() -> None:
    exc = CaseAssertionError("ACLR 超限", expected="<= 45 dB", actual="47.2 dB", case="aclr")
    assert exc.expected == "<= 45 dB"
    assert exc.actual == "47.2 dB"
    assert exc.context["expected"] == "<= 45 dB"
    assert exc.context["actual"] == "47.2 dB"


def test_catch_all_by_base() -> None:
    errors = [
        ConfigNotFoundError("a"),
        InstrumentConnectionError("b"),
        CaseAssertionError("c"),
    ]
    caught = []
    for err in errors:
        try:
            raise err
        except RruTestKitError as exc:
            caught.append(exc.category)
    assert caught == ["config", "instrument", "case"]
