"""现场留存：失败用例的原始数据、日志与截图归档。

目录结构：
    artifacts/<run_id>/<case_name>/
        result.json   用例结果
        error.json    异常详情（含 category 与上下文）
        stdout.log    控制台输出
        stderr.log    错误输出
        *.json/*.txt/*.png  用例自行留存的现场文件
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from rru_testkit.exceptions import RruTestKitError

_UNSAFE = re.compile(r"[^0-9A-Za-z._-]+")


def safe_name(name: str) -> str:
    """把用例名转成安全的目录名。"""
    cleaned = _UNSAFE.sub("_", name).strip("_")
    return cleaned or "case"


class CaseArtifacts:
    """单个用例的现场目录。"""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)

    def save_text(self, filename: str, content: str) -> Path:
        path = self.directory / filename
        path.write_text(content, encoding="utf-8")
        return path

    def save_bytes(self, filename: str, data: bytes) -> Path:
        path = self.directory / filename
        path.write_bytes(data)
        return path

    def save_json(self, filename: str, payload: Any) -> Path:
        path = self.directory / filename
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        return path

    def save_exception(self, exc: BaseException) -> Path:
        if isinstance(exc, RruTestKitError):
            payload = exc.to_dict()
        else:
            payload = {
                "type": type(exc).__name__,
                "category": "unknown",
                "message": str(exc),
                "context": {},
            }
        return self.save_json("error.json", payload)


class ArtifactStore:
    """按运行批次管理现场目录。"""

    def __init__(self, root: str | Path = "artifacts", run_id: str | None = None) -> None:
        self.run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
        self.root = Path(root) / self.run_id

    def case(self, name: str) -> CaseArtifacts:
        return CaseArtifacts(self.root / safe_name(name))
