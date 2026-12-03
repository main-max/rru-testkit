# 项目配置：`pyproject.toml` 逐段说明

> 对应学习路线图阶段二「打包与依赖管理」。
> 示例取自项目根目录 `pyproject.toml`。

## 1. `pyproject.toml` 是什么

它是 Python 项目的**统一配置文件**（PEP 518 / 621 标准）。

以前一个项目要散着写好几个文件：

| 旧文件 | 管什么 | 现在归到 |
|---|---|---|
| `setup.py` / `setup.cfg` | 打包、元数据 | `[build-system]` + `[project]` |
| `requirements.txt` | 依赖 | `[project.dependencies]` / `[project.optional-dependencies]` |
| `pytest.ini` | pytest 行为 | `[tool.pytest.ini_options]` |
| `.flake8` / `tox.ini` | lint 配置 | `[tool.ruff]` |
| `pyrightconfig.json` | 类型检查 | `[tool.pyright]` |

现在全收进这一个文件。每个工具只认自己的 `[tool.xxx]` 段，互不干扰。改配置不用翻五六个文件。

## 2. 本项目完整配置

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "rru-testkit"
version = "0.1.0"
description = "RRU 自动化测试工具包"
requires-python = ">=3.10"
dependencies = []

[project.optional-dependencies]
dev = ["pytest>=8", "pytest-html", "pytest-cov", "pydantic", "pyyaml", "typer", "ruff", "pyright", "pre-commit"]

[project.entry-points.pytest11]
rru-testkit = "rru_testkit.report.pytest_plugin"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
addopts = "--html=reports/report.html --self-contained-html"

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I"]

[tool.pyright]
include = ["src", "tests"]
extraPaths = ["src"]
pythonVersion = "3.10"
typeCheckingMode = "basic"
```

## 3. 逐段拆解

### 3.1 `[build-system]` — 用什么工具打包

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
```

告诉 `pip` / `uv`：**这个项目用 setuptools 构建**。

- `requires`：构建前先装这些包
- `build-backend`：具体用哪个构建后端

你第 1 周做的 `pip install -e .` 能成功，就是这一段在起作用。

### 3.2 `[project]` — 包的元数据（PEP 621）

```toml
[project]
name = "rru-testkit"
version = "0.1.0"
description = "RRU 自动化测试工具包"
requires-python = ">=3.10"
dependencies = []
```

| 字段 | 作用 | 本项目取值 |
|---|---|---|
| `name` | 包名，`pip install` / `pip show` 用 | `rru-testkit` |
| `version` | 版本号 | `0.1.0` |
| `description` | 一句话描述 | RRU 自动化测试工具包 |
| `requires-python` | 最低 Python 版本（低于会拒绝安装） | `>=3.10` |
| `dependencies` | **运行时**依赖（装包时自动装） | 空 `[]` |

为什么 `dependencies` 是空的？因为这个测试工具包的**源码本身不依赖第三方库**——pytest、pydantic 这些是开发和测试时才需要，所以放到了下面的 `dev` 可选组里，避免「只想用包的人」被迫装一堆开发工具。

### 3.3 `[project.optional-dependencies]` — 可选依赖组

```toml
[project.optional-dependencies]
dev = ["pytest>=8", "pytest-html", "pytest-cov", "pydantic", "pyyaml", "typer", "ruff", "pyright", "pre-commit"]
```

`dev` 是一个可选依赖组，安装时用方括号选：

```bash
pip install -e ".[dev]"     # 装包 + dev 组
pip install -e .            # 只装包，不装 dev 组
```

这样运行时依赖和开发依赖分开，仓库更干净。昨天接入 pytest-html 时，就是把 `"pytest-html"` 加进了这个 `dev` 列表。

### 3.4 `[project.entry-points.pytest11]` — 注册 pytest 插件

```toml
[project.entry-points.pytest11]
rru-testkit = "rru_testkit.report.pytest_plugin"
```

这是**最容易被忽略但最关键**的一段。`pytest11` 是 pytest 插件的入口点组，把 `rru_testkit.report.pytest_plugin` 注册成插件后：

- 直接跑 `pytest`，不用加 `-p rru_testkit.report.pytest_plugin`
- 失败现场留存、报告附件自动生效

前提：包用 `pip install -e .` 装过（入口点在安装时写入环境）。如果没装，pytest 找不到这个插件。

### 3.5 `[tool.setuptools.packages.find]` — 源码在哪

```toml
[tool.setuptools.packages.find]
where = ["src"]
```

告诉 setuptools 去 `src/` 下找包。这就是 **src layout**——源码放在 `src/rru_testkit/` 而不是根目录，打包和导入更规范。

### 3.6 `[tool.pytest.ini_options]` — pytest 行为

```toml
[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
addopts = "--html=reports/report.html --self-contained-html"
```

| 字段 | 作用 |
|---|---|
| `pythonpath = ["src"]` | 把 `src` 加进导入路径，不装包也能 `import rru_testkit` |
| `testpaths = ["tests"]` | 默认只跑 `tests/` 下的用例 |
| `addopts` | 每次跑 pytest 自动追加的参数 |

`addopts` 这行是昨天加的：`--html=reports/report.html --self-contained-html`，所以现在跑 `pytest` 会自动生成一份自包含的 HTML 报告，不用手动加参数。

### 3.7 `[tool.ruff]` / `[tool.ruff.lint]` — 代码检查

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I"]
```

- `line-length = 100`：单行最长 100 字符
- `select = ["E", "F", "I"]`：检查三类规则
  - `E`：pycodestyle 风格错误
  - `F`：pyflakes（未使用的导入/变量）
  - `I`：isort（导入排序）

pre-commit 里的 `ruff check` 和 `ruff format` 两个钩子都读这里的配置。

### 3.8 `[tool.pyright]` — 类型检查

```toml
[tool.pyright]
include = ["src", "tests"]
extraPaths = ["src"]
pythonVersion = "3.10"
typeCheckingMode = "basic"
```

| 字段 | 作用 |
|---|---|
| `include` | 检查哪些目录 |
| `extraPaths` | 额外的导入搜索路径（让 `rru_testkit` 可解析） |
| `pythonVersion` | 按哪个 Python 版本的语法检查 |
| `typeCheckingMode` | 严格度：`basic`（平衡）/ `standard` / `strict` |

pre-commit 的 `pyright` 钩子读这里。昨天 `report.extras` 赋值被 pyright 拦住，就是这套配置在把关——后来改成 `setattr` 绕过了静态属性检查。

## 4. 它和其他文件怎么协作

```
pyproject.toml
   ├─ [build-system] + [project] + [tool.setuptools] ──→ pip install -e .  能装
   ├─ [project.entry-points.pytest11] ──────────────────→ pytest 自动加载插件
   ├─ [tool.pytest.ini_options] ────────────────────────→ pytest 跑测 + 出报告
   ├─ [tool.ruff] ──────────────────────────────────────→ .pre-commit-config.yaml 的 ruff 钩子
   └─ [tool.pyright] ───────────────────────────────────→ .pre-commit-config.yaml 的 pyright 钩子
```

注意：`pre-commit` 本身的钩子列表写在 `.pre-commit-config.yaml`（哪个钩子、跑什么命令），而每个工具的**具体规则**写在 `pyproject.toml` 的 `[tool.xxx]` 里。两者分工：前者管「跑不跑」，后者管「怎么查」。

## 5. 四条实践规则

**改配置只动对应那一段，别顺手改别的。**
比如加依赖只改 `[project.optional-dependencies]`，加 pytest 参数只改 `addopts`。TOML 是段落结构，改一段不影响其他段。

**新增第三方库先想清楚放哪组。**
- 源码里 `import` 用到的 → 放 `[project.dependencies]`（运行时）
- 只在测试/开发/构建时用的 → 放 `[project.optional-dependencies].dev`

本项目目前运行时无第三方依赖，所以 `dependencies = []`，全在 `dev` 组。

**`addopts` 里放的参数会影响所有 pytest 调用。**
包括测试里用 `subprocess` 起的 pytest（如 `test_artifacts.py` 的端到端用例）。加全局参数前确认不会让子进程测试失败。

**工具版本和配置要匹配。**
`requires-python`、`pythonVersion`、本机解释器三者最好一致。本机是 3.10.18，配置写的都是 `3.10`，一致。不一致时 pyright 可能报语法错误、pip 可能拒绝安装。

## 6. 验证命令

```bash
# 1. 看包是否被正确识别（元数据来自 [project]）
pip show rru-testkit

# 2. 确认 pytest 插件已注册（入口点生效）
pytest --trace-config 2>&1 | findstr rru_testkit

# 3. 跑一次，确认 addopts 自动生成报告
pytest -q
# 预期末尾出现：Generated html report: .../reports/report.html

# 4. 手动触发 ruff，确认它读到了 [tool.ruff] 配置
ruff check src/ tests/

# 5. 手动触发 pyright，确认它读到了 [tool.pyright] 配置
pyright
```

第 2 条能搜到 `rru_testkit.report.pytest_plugin`，就说明入口点注册成功；搜不到说明包没装，需要先 `pip install -e .`。

## 7. 一句话总结

`pyproject.toml` 是项目的**总开关**：`[build-system]` / `[project]` 管打包安装，`[project.entry-points]` 管插件注册，`[tool.xxx]` 管每个工具的行为。打包、依赖、测试、lint、类型检查的配置全在这一个文件里，改哪段就动哪段。
