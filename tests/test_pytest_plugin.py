"""pytest 插件测试：失败留存钩子与报告附件渲染。"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from rru_testkit.report.artifacts import CaseArtifacts
from rru_testkit.report.pytest_plugin import _render_artifact_block


def test_render_empty_dir_returns_none(tmp_path: Path) -> None:
    case = CaseArtifacts(tmp_path / "case")
    assert _render_artifact_block(case) is None


def test_render_text_file_uses_pre(tmp_path: Path) -> None:
    case = CaseArtifacts(tmp_path / "case")
    case.save_text("error.json", '{"type": "CaseAssertionError"}')
    block = _render_artifact_block(case)
    assert block is not None
    assert "<pre>" in block
    assert "CaseAssertionError" in block
    assert "失败现场留存" in block


def test_render_escapes_html(tmp_path: Path) -> None:
    case = CaseArtifacts(tmp_path / "case")
    case.save_text("raw.txt", "<script>alert(1)</script>")
    block = _render_artifact_block(case)
    assert block is not None
    assert "<script>" not in block
    assert "&lt;script&gt;" in block


def test_render_image_embeds_base64(tmp_path: Path) -> None:
    case = CaseArtifacts(tmp_path / "case")
    case.save_bytes("shot.png", b"\x89PNG\r\n")
    block = _render_artifact_block(case)
    assert block is not None
    assert "data:image/png;base64," in block
    assert "<img" in block


def test_hook_saves_failure_artifacts(pytester: pytest.Pytester) -> None:
    pytester.makepyfile(
        test_boom=("def test_boom():\n    print('hello-stdout')\n    assert False, 'boom'\n")
    )
    result = pytester.runpytest("--artifacts-dir=artifacts", "-p", "no:cacheprovider")
    result.assert_outcomes(failed=1)
    result_files = list((pytester.path / "artifacts").rglob("result.json"))
    assert len(result_files) == 1
    case_dir = result_files[0].parent
    result_data = json.loads(result_files[0].read_text(encoding="utf-8"))
    assert result_data["phase"] == "call"
    assert result_data["failed"] is True
    assert (case_dir / "stdout.log").read_text(encoding="utf-8").strip() == "hello-stdout"
    error = json.loads((case_dir / "error.json").read_text(encoding="utf-8"))
    assert error["type"] == "AssertionError"


def test_hook_attaches_report_extras(tmp_path: Path) -> None:
    (tmp_path / "test_attach.py").write_text(
        "def test_attach(artifacts):\n"
        "    artifacts.save_text('raw.txt', 'trace-abc')\n"
        "    assert False\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "test_attach.py",
            "-q",
            "--artifacts-dir=artifacts",
            "--html=report.html",
            "--self-contained-html",
            "-p",
            "no:cacheprovider",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    html_text = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert "trace-abc" in html_text
    assert "raw.txt" in html_text
    # self-contained 报告用 JSON 编码数据，中文以 unicode 转义形式存储
    assert "失败现场留存".encode("unicode_escape").decode() in html_text
