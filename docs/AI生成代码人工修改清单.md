# AI 生成代码人工修改清单

> 对应每日待办 12-05（周六复盘）：整理 AI 生成代码的人工修改清单。
> 项目规则：涉及 AI 的任务一律保留人工校验——生成内容必须过单测或人工核对，记录修改点，进 Git 留痕。

## 1. 目的

AI 生成的代码不能直接信任。本清单记录每一批 AI 生成的代码：**生成了什么、怎么校验的、人工改了哪里、为什么改**，让每处修改都能讲清原因，并可通过 commit 追溯。

## 2. 已交付的 AI 生成代码清单

按 commit 时间倒序。校验方式：单测全绿 / ruff + pyright 通过 / 浏览器实测（报告附件）。

| commit | AI 生成内容 | 主要文件 | 校验方式 | 结果 |
| --- | --- | --- | --- | --- |
| `192a8f2` | 接入 pytest-html，失败现场附件挂入报告 | `report/pytest_plugin.py`、`pyproject.toml` | 51 条单测全绿 + 浏览器实测附件渲染（文本/截图 base64 内嵌） | 通过 |
| `f24d538` | 用例层接入数据驱动，5 条用例由 YAML 描述 | `case/loader.py`、`configs/cases.yaml` | 单测全绿 | 通过 |
| `0d7d2bb` | 失败现场自动留存 + pytest 插件接入 | `report/artifacts.py`、`report/pytest_plugin.py` | 单测 + 子进程端到端 | 通过 |
| `b17bf2e` | 分层异常体系 + 序列化（`to_dict`） | `exceptions.py` | 16 条异常单测 | 通过 |
| `f151aee` | 按 config/instrument/case/report 分层 + 统一日志 | `src/` 目录、`logging.py` | 单测全绿 | 通过 |
| `628c484` | 机型/频段/带宽/限值配置模型与校验 | `config/models.py` | 单测全绿 | 通过 |
| `09d0de4` | 接入 ruff / pyright / pre-commit 质量门禁 | `.pre-commit-config.yaml`、`pyproject.toml` | 提交钩子跑通 | 通过 |

## 3. 记录在案的修改 / 决策点

> 只记录有证据（代码或 commit 可查）的修改点；无修改记录的标注「无」，不编造。

### 3.1 pytest-html：`report.extras` 赋值被 pyright 拦截

- **位置**：`report/pytest_plugin.py`（commit `192a8f2`）
- **AI 初稿做法**：直接 `report.extras = extras_list` 把附件挂进 pytest 报告。
- **问题**：pyright 报错——pytest 的 `TestReport.extras` 是运行时动态属性，静态类型定义里没有，直接赋值不被类型检查接受。
- **修正**：改用 `getattr(report, "extras", None)` 读取 + `setattr(report, "extras", extras_list)` 写入，绕过静态属性检查。
- **原因**：功能上 `extras` 确实存在于运行时（pytest-html 依赖它），但类型存根未声明；`setattr` 是 pyright 认可的动态属性写入方式，既保留功能又通过门禁。
- **证据**：当前文件第 94–96 行。

### 3.2 异常专属字段「双写」设计决策

- **位置**：`exceptions.py`（commit `b17bf2e`）
- **决策**：`InstrumentTimeoutError.timeout_s`、`CaseAssertionError.expected/actual` 等专属字段，**同时**存为实例属性和放进 `context` 字典。
- **原因**：属性方便业务代码 `exc.timeout_s` 访问；`context` 供 `to_dict()` 统一序列化进失败现场 `error.json`。二者缺一不可，避免「能访问但留不下来」或「留下来但访问麻烦」。
- **证据**：`exceptions.py` 中 `InstrumentTimeoutError` / `CaseAssertionError` 的 `__init__`。

### 3.3 限值 `spec_ref` 设为必填（本次补进度）

- **位置**：`config/models.py`、`configs/example.yaml`（今日提交）
- **决策**：`Limit.spec_ref` 设为 `min_length=1` 必填。
- **原因**：对应学习路线图阶段四「限值可追溯到表号」的掌握要求——如果允许空，就会退化成硬编码数字，失去规范来源。必填强制每个限值带上 `TS 36.104 Table x.x-x` 出处。
- **证据**：`Limit` 模型 + `test_config.py::test_limit_without_spec_ref_rejected`。

### 3.4 其余 commit

`f24d538`（数据驱动）、`0d7d2bb`（失败留存）、`f151aee`（分层）、`628c484`（配置模型）、`09d0de4`（门禁）：经单测与人工核对通过，**未记录需要人工修改的点**。若后续回看发现问题，在此补记。

## 4. 校验方法清单（每次 AI 生成后必走）

1. **单测**：`pytest -q` 全绿，新增功能必须补对应测试。
2. **静态检查**：`ruff check` / `ruff format` / `pyright` 无错误（pre-commit 会自动跑）。
3. **人工核对**：涉及协议限值 / 报告渲染 / 业务判定的，人工对照规范原文或浏览器实测。
4. **留痕**：修改点记入本清单，并随 commit 进 Git。

## 5. 后续填写模板

每次 AI 生成一批代码后，复制下面模板追加到第 3 节：

```
### 3.x <一句话标题>

- 位置：<文件>（commit <hash>）
- AI 初稿做法：<描述>
- 问题 / 人工修改：<描述>
- 原因：<为什么这么改>
- 证据：<行号或测试名>
```

若无修改，写：「经单测与人工核对通过，未记录修改点。」
