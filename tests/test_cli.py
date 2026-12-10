"""CLI 子命令测试：validate / list / run。"""

from pathlib import Path

from typer.testing import CliRunner

from rru_testkit.cli import app

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "configs" / "example.yaml"
CASES = ROOT / "configs" / "cases.yaml"
runner = CliRunner()


def test_validate_ok() -> None:
    result = runner.invoke(app, ["validate", str(CONFIG)])
    assert result.exit_code == 0
    assert "校验通过" in result.output


def test_validate_invalid_returns_nonzero(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "schema_version: 1\n"
        "models:\n"
        "  - name: RRU-X\n"
        "    power_class: low\n"
        "    bands:\n"
        "      - name: n78\n"
        "        dl_mhz: [3300, 3800]\n"
        "        bandwidths: [25]\n",
        encoding="utf-8",
    )
    result = runner.invoke(app, ["validate", str(bad)])
    assert result.exit_code == 1
    assert "models[0].bands[0].bandwidths[0]" in result.output


def test_validate_missing_file_returns_nonzero(tmp_path: Path) -> None:
    result = runner.invoke(app, ["validate", str(tmp_path / "none.yaml")])
    assert result.exit_code == 1
    assert "配置读取失败" in result.output


def test_list_shows_models_and_bands() -> None:
    result = runner.invoke(app, ["list", str(CONFIG)])
    assert result.exit_code == 0
    assert "RRU-3.5G-H" in result.output
    assert "n78" in result.output


def test_run_all_pass() -> None:
    result = runner.invoke(app, ["run", str(CONFIG), "--cases", str(CASES)])
    assert result.exit_code == 0
    assert "5 通过" in result.output


def test_run_failed_case_returns_nonzero(tmp_path: Path) -> None:
    path = tmp_path / "cases.yaml"
    path.write_text(
        "cases:\n"
        "  - id: will-fail\n"
        "    kind: limit_pass\n"
        "    params: {measured: 50.0, limit: 45.0}\n"
        "    expect: true\n",
        encoding="utf-8",
    )
    result = runner.invoke(app, ["run", str(CONFIG), "--cases", str(path)])
    assert result.exit_code == 1
    assert "FAIL" in result.output


def test_run_missing_cases_file_returns_nonzero(tmp_path: Path) -> None:
    result = runner.invoke(app, ["run", str(CONFIG), "--cases", str(tmp_path / "none.yaml")])
    assert result.exit_code == 1
    assert "用例读取失败" in result.output
