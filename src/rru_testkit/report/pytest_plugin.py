"""pytest 插件：用例失败时自动留存现场，并把附件挂到 HTML 报告。"""

from __future__ import annotations

import base64
import html

import pytest

from rru_testkit.report.artifacts import ArtifactStore, CaseArtifacts

STORE_KEY = pytest.StashKey[ArtifactStore]()

try:
    from pytest_html import extras as _html_extras
except ImportError:  # pragma: no cover - 未安装 pytest-html 时仅留存到磁盘
    _html_extras = None


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("rru-testkit")
    group.addoption("--artifacts-dir", default="artifacts", help="现场留存根目录")
    group.addoption("--artifacts-run-id", default=None, help="本次运行的目录名")


def pytest_configure(config: pytest.Config) -> None:
    artifacts_dir: str = config.getoption("--artifacts-dir") or "artifacts"
    run_id: str | None = config.getoption("--artifacts-run-id")
    config.stash[STORE_KEY] = ArtifactStore(artifacts_dir, run_id)


@pytest.fixture()
def artifacts(request: pytest.FixtureRequest) -> CaseArtifacts:
    """单个用例的现场目录，可主动留存原始数据或截图。"""
    store: ArtifactStore = request.config.stash[STORE_KEY]
    return store.case(request.node.nodeid)


_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg"}


def _render_artifact_block(case: CaseArtifacts) -> str | None:
    """把用例现场目录渲染成一段自包含 HTML，挂到报告 extras。"""
    files = sorted(p for p in case.directory.iterdir() if p.is_file())
    if not files:
        return None
    parts = [
        f"<details open><summary>失败现场留存：{len(files)} 个文件 "
        f"（{html.escape(str(case.directory))}）</summary>"
    ]
    for path in files:
        name = html.escape(path.name)
        if path.suffix.lower() in _IMAGE_SUFFIXES:
            mime = "svg+xml" if path.suffix.lower() == ".svg" else path.suffix[1:]
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            body = f'<img src="data:image/{mime};base64,{data}" />'
        else:
            text = path.read_text(encoding="utf-8", errors="replace")
            body = f"<pre>{html.escape(text)}</pre>"
        parts.append(f"<details><summary>{name}</summary>{body}</details>")
    parts.append("</details>")
    return "".join(parts)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]):
    report: pytest.TestReport = yield
    if report.when not in ("setup", "call") or not report.failed:
        return report

    store: ArtifactStore = item.config.stash[STORE_KEY]
    case = store.case(item.nodeid)

    case.save_json(
        "result.json",
        {
            "nodeid": item.nodeid,
            "phase": report.when,
            "duration_s": round(report.duration, 6),
            "failed": report.failed,
            "longrepr": report.longreprtext,
        },
    )
    if report.capstdout:
        case.save_text("stdout.log", report.capstdout)
    if report.capstderr:
        case.save_text("stderr.log", report.capstderr)
    if call.excinfo is not None:
        case.save_exception(call.excinfo.value)

    if _html_extras is not None:
        block = _render_artifact_block(case)
        if block:
            extras_list = list(getattr(report, "extras", None) or [])
            extras_list.append(_html_extras.html(block))
            setattr(report, "extras", extras_list)
    return report
