# 阶段 A 验收记录

> 对应学习路线图阶段 A（一~六），每日待办第 3 周 12-11「一条命令跑通示例，录 1 分钟演示」。
> 验收环境：Windows 10、Python 3.10、仓库 `D:\gitclone\rru-testkit`。
> 本页所有命令与输出均为实测结果。

## 1. 验收标准

| 标准 | 要求 | 结论 |
|---|---|---|
| 一条命令跑通示例 | `rru-testkit run` 完成校验 + 执行 + 汇总 | 通过 |
| 可交付标准 | 他人按 README 与本文档可复现 | 通过 |
| 演示可复现 | 1 分钟演示脚本固定、输出可预期 | 通过（录屏由本人按第 3 节执行） |
| 质量门禁 | ruff / pyright / pre-commit 全过 | 通过 |
| 覆盖率 | 不低于 70% | 通过（96%） |

## 2. 验收实测

### 2.1 配置校验

```bash
rru-testkit validate configs/example.yaml
```

```
校验通过: configs\example.yaml（机型 2 个、频段 3 个、限值 3 条）
exit=0
```

### 2.2 配置清单

```bash
rru-testkit list configs/example.yaml
```

```
配置: configs\example.yaml
RRU-3.5G-H（high）
  n78  3300-3800 MHz  带宽 20/40/60/80/100 MHz
  n41  2496-2690 MHz  带宽 20/40/60 MHz
RRU-2.6G-M（medium）
  n41  2496-2690 MHz  带宽 20/40 MHz
exit=0
```

### 2.3 一条命令跑通用例

```bash
rru-testkit run configs/example.yaml --cases configs/cases.yaml
```

```
PASS  limit-aclr-fail
PASS  bw-n78-100m
PASS  aclr-margin-calc
PASS  power-46dbm
PASS  freq-n78-3500
结果: 5 通过, 0 失败, 共 5 条
exit=0
```

### 2.4 非法配置必须失败（门禁有效性验证）

用一个非法配置（频段范围倒置 + 非法带宽 25）验证退出码：

```bash
rru-testkit validate %TEMP%\acc_bad.yaml
```

```
配置校验失败: C:\Users\...\Temp\acc_bad.yaml（共 2 处问题）
  - models[0].bands[0].dl_mhz: 频段范围非法: 3800.0 - 3300.0 MHz（实际值: [3800, 3300]）
  - models[0].bands[0].bandwidths[0]: 取值不合法，可选值为 5, 10, 15, 20, 40, 60, 80 或 100（实际值: 25）
exit=1
```

一次列出全部问题、带字段路径与实际值，退出码非零，可直接用于 CI 门禁。

### 2.5 测试与覆盖率

```bash
python -m coverage run -m pytest tests -q
python -m coverage report
```

```
75 passed in 4.67s
TOTAL                                       394     14    96%
```

覆盖率门限写在 `pyproject.toml` 的 `[tool.coverage.report] fail_under = 70`，低于门限时 `coverage report` 返回非零退出码。

> 注意：不要用 `pytest --cov` 判断覆盖率。entry point 插件在 coverage 启动前已被导入，会漏计类/函数定义行，实测虚低到 72%。

## 3. 1 分钟演示脚本

按顺序执行，每步之间有可见输出变化，全程约 60 秒。

| 时间 | 动作 | 预期结果 |
|---|---|---|
| 0-10s | `rru-testkit validate configs/example.yaml` | 打印机型/频段/限值数量，exit=0 |
| 10-25s | `rru-testkit list configs/example.yaml` | 打印 2 个机型、3 个频段的带宽清单 |
| 25-40s | `rru-testkit run configs/example.yaml --cases configs/cases.yaml` | 5 条用例 PASS，汇总一行 |
| 40-50s | 修改 YAML 带宽为 25 后重跑 `validate` | 中文报错定位到字段，exit=1 |
| 50-60s | `python -m coverage run -m pytest tests -q` + `coverage report` | 75 passed、96%、门限 70% |

演示要点：第 4 步体现「非法配置秒级定位」，第 5 步体现「质量门禁可量化」。

## 4. 阶段 A 交付物清单

| 层 | 模块 | 说明 |
|---|---|---|
| 配置 | `config/models.py` | pydantic v2 模型 + 校验 + 中文报错定位 + `spec_ref` 可追溯 |
| 用例 | `case/`、`configs/cases.yaml` | 数据驱动，新增用例只改 YAML |
| 报告 | `report/pytest_plugin.py`、`report/artifacts.py` | 失败现场留存 + pytest-html 附件挂载 |
| CLI | `cli.py` | `validate` / `list` / `run` |
| 异常 | `exceptions.py` | 带上下文异常层级 + `category` 分流 |
| 日志 | `logging.py` | 幂等初始化、统一格式 |
| 工程 | `pyproject.toml`、`.pre-commit-config.yaml` | 打包、entry points、覆盖率门限、三项门禁 |

## 5. 遗留与边界

| 项 | 状态 |
|---|---|
| 1 分钟演示录屏 | 脚本已固定，录屏由本人执行 |
| teardown 阶段失败不留存现场 | 已知边界，阶段 C 扩展 |
| 仪器层 | 仅最小骨架，阶段 B 填充 |

## 6. 一句话结论

阶段 A 验收通过：配置驱动 + 数据驱动 + 失败可追溯 + 命令行入口 + 覆盖率门禁全部跑通，一条 `rru-testkit run` 即可完成校验、执行与汇总，非法配置与失败用例均以非零退出码阻断。
