"""命令行入口：validate / list / run 三个子命令。"""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

import typer

from rru_testkit.case import CHECKS, load_cases
from rru_testkit.config import TestConfig, load_config
from rru_testkit.exceptions import RruTestKitError

app = typer.Typer(help="RRU 测试工具命令行", no_args_is_help=True)

DEFAULT_CASES = Path("configs/cases.yaml")


def _fail(message: str) -> NoReturn:
    """把错误写到 stderr 并以非零退出码结束。"""
    typer.echo(message, err=True)
    raise typer.Exit(code=1)


def _load(config: Path) -> TestConfig:
    """加载配置，把文件与校验错误统一转成命令行可读报错。"""
    try:
        return load_config(config)
    except OSError as exc:
        _fail(f"配置读取失败: {exc}")
    except RruTestKitError as exc:
        _fail(str(exc))


@app.command()
def validate(config: Path = typer.Argument(..., help="配置文件路径")) -> None:
    """校验配置，非法时返回非零退出码。"""
    cfg = _load(config)
    bands = sum(len(model.bands) for model in cfg.models)
    limits = sum(len(model.limits) for model in cfg.models)
    typer.echo(
        f"校验通过: {config}（机型 {len(cfg.models)} 个、频段 {bands} 个、限值 {limits} 条）"
    )


@app.command(name="list")
def list_models(config: Path = typer.Argument(..., help="配置文件路径")) -> None:
    """列出机型、频段与带宽。"""
    cfg = _load(config)
    typer.echo(f"配置: {config}")
    for model in cfg.models:
        typer.echo(f"{model.name}（{model.power_class}）")
        for band in model.bands:
            low, high = band.dl_mhz
            widths = "/".join(str(int(width)) for width in band.bandwidths)
            typer.echo(f"  {band.name:<4} {low:g}-{high:g} MHz  带宽 {widths} MHz")


@app.command()
def run(
    config: Path = typer.Argument(..., help="配置文件路径"),
    cases: Path = typer.Option(DEFAULT_CASES, "--cases", "-c", help="用例 YAML 路径"),
) -> None:
    """校验配置并执行数据驱动用例，存在失败时返回非零退出码。"""
    _load(config)
    try:
        specs = load_cases(cases)
    except OSError as exc:
        _fail(f"用例读取失败: {exc}")
    except RruTestKitError as exc:
        _fail(str(exc))

    failed = 0
    for spec in specs:
        actual = CHECKS[spec.kind](spec.params)
        ok = actual == spec.expect
        if not ok:
            failed += 1
        typer.echo(f"{'PASS' if ok else 'FAIL'}  {spec.id}")

    typer.echo(f"结果: {len(specs) - failed} 通过, {failed} 失败, 共 {len(specs)} 条")
    if failed:
        raise typer.Exit(code=1)


if __name__ == "__main__":  # pragma: no cover
    app()
