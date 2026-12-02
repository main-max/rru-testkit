"""用例数据加载：读取 YAML 并校验。"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import yaml
from pydantic import ValidationError

from rru_testkit.case.checks import CHECKS, CheckFn
from rru_testkit.case.models import CaseSpec
from rru_testkit.exceptions import CaseSetupError


def load_cases(
    path: str | Path,
    checks: Mapping[str, CheckFn] | None = None,
) -> list[CaseSpec]:
    """加载用例数据，校验结构、类型与 id 唯一性。"""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("cases"), list):
        raise CaseSetupError("用例文件缺少 cases 列表", path=str(path))

    try:
        specs = [CaseSpec.model_validate(item) for item in raw["cases"]]
    except ValidationError as exc:
        raise CaseSetupError("用例定义非法", path=str(path), error=str(exc)) from exc

    registry = checks if checks is not None else CHECKS
    unknown = [spec.kind for spec in specs if spec.kind not in registry]
    if unknown:
        raise CaseSetupError("存在未知用例类型", kinds=unknown)

    ids = [spec.id for spec in specs]
    if len(ids) != len(set(ids)):
        raise CaseSetupError("用例 id 重复", ids=ids)

    return specs
