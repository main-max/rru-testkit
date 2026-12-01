"""pytest 插件：用例失败时自动留存现场。"""

from __future__ import annotations

import pytest

from rru_testkit.report.artifacts import ArtifactStore, CaseArtifacts

STORE_KEY = pytest.StashKey[ArtifactStore]()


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
    return report
