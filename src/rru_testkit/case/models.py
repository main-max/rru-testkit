"""用例定义模型：一条用例由数据描述，不含执行逻辑。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CaseSpec(BaseModel):
    """单条用例的数据定义。"""

    id: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    description: str = ""
    params: dict[str, Any]
    expect: Any
