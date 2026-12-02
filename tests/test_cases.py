"""数据驱动用例：新增用例只改 configs/cases.yaml。"""

from pathlib import Path

import pytest

from rru_testkit.case import CHECKS, CaseSpec, load_cases
from rru_testkit.exceptions import CaseSetupError

CASES_PATH = Path(__file__).resolve().parent.parent / "configs" / "cases.yaml"
CASES = load_cases(CASES_PATH)


def test_five_cases_loaded() -> None:
    assert len(CASES) == 5
    assert all(isinstance(spec, CaseSpec) for spec in CASES)


@pytest.mark.parametrize("spec", CASES, ids=[spec.id for spec in CASES])
def test_case_data_driven(spec: CaseSpec) -> None:
    check = CHECKS[spec.kind]
    actual = check(spec.params)
    assert actual == spec.expect, (
        f"{spec.id}: 期望 {spec.expect!r}，实际 {actual!r}，说明 {spec.description}"
    )


def test_new_case_needs_only_data(tmp_path: Path) -> None:
    content = CASES_PATH.read_text(encoding="utf-8")
    content += (
        "  - id: extra-limit-pass\n"
        "    kind: limit_pass\n"
        "    description: 新增用例未改动任何 Python 代码\n"
        "    params: {measured: 40.0, limit: 45.0}\n"
        "    expect: true\n"
    )
    path = tmp_path / "cases.yaml"
    path.write_text(content, encoding="utf-8")

    cases = load_cases(path)
    assert len(cases) == 6
    last = cases[-1]
    assert CHECKS[last.kind](last.params) == last.expect


def test_unknown_kind_rejected(tmp_path: Path) -> None:
    path = tmp_path / "cases.yaml"
    path.write_text(
        "cases:\n  - id: x\n    kind: not_exist\n    params: {}\n    expect: true\n",
        encoding="utf-8",
    )
    with pytest.raises(CaseSetupError):
        load_cases(path)


def test_duplicate_id_rejected(tmp_path: Path) -> None:
    path = tmp_path / "cases.yaml"
    path.write_text(
        "cases:\n"
        "  - id: dup\n"
        "    kind: limit_pass\n"
        "    params: {measured: 1, limit: 2}\n"
        "    expect: true\n"
        "  - id: dup\n"
        "    kind: limit_pass\n"
        "    params: {measured: 1, limit: 2}\n"
        "    expect: true\n",
        encoding="utf-8",
    )
    with pytest.raises(CaseSetupError):
        load_cases(path)


def test_invalid_schema_rejected(tmp_path: Path) -> None:
    path = tmp_path / "cases.yaml"
    path.write_text(
        "cases:\n  - id: broken\n    kind: limit_pass\n",
        encoding="utf-8",
    )
    with pytest.raises(CaseSetupError):
        load_cases(path)


def test_missing_cases_key_rejected(tmp_path: Path) -> None:
    path = tmp_path / "cases.yaml"
    path.write_text("items: []\n", encoding="utf-8")
    with pytest.raises(CaseSetupError):
        load_cases(path)
