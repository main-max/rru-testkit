# 正则与字符串清洗：`re.sub` 做命名安全化 `safe_name()`

> 对应学习路线图阶段一「正则与字符串清洗」，掌握要求：会用 `re.sub` 做命名安全化。
> 示例取自 `src/rru_testkit/report/artifacts.py`。

## 1. 是什么 / 为什么需要

pytest 的用例 nodeid 长这样：

```
tests/test_a.py::test_b[bw=20]
```

里面的 `/`、`::`、`[`、`]`、`=` **不能直接当目录名**（`/` 是路径分隔符，`::` 在 Windows 非法）。`safe_name()` 把 nodeid 清洗成一个跨平台都安全、稳定的目录名：

```
tests/test_a.py::test_b[bw=20]  →  tests_test_a.py_test_b_bw_20
```

核心工具是 `re.sub`：**正则匹配 + 替换**。

## 2. 本项目怎么用

### 2.1 实现（3 行）

[artifacts.py#L22-L28](file:///d:/gitclone/rru-testkit/src/rru_testkit/report/artifacts.py#L22-L28)

```python
import re

_UNSAFE = re.compile(r"[^0-9A-Za-z._-]+")            # ① 预编译正则

def safe_name(name: str) -> str:
    cleaned = _UNSAFE.sub("_", name).strip("_")       # ② 替换 + 去首尾下划线
    return cleaned or "case"                           # ③ 空值兜底
```

### 2.2 调用位置

[artifacts.py#L77](file:///d:/gitclone/rru-testkit/src/rru_testkit/report/artifacts.py#L77) 用它生成用例目录名：

```python
def case(self, name: str) -> CaseArtifacts:
    return CaseArtifacts(self.root / safe_name(name))
```

传进来的是 pytest nodeid，出来的是安全目录名。

## 3. 关键点拆解

### 3.1 正则 `[^0-9A-Za-z._-]+` 逐字符解读

| 片段 | 含义 |
|---|---|
| `[...]` | 字符集，匹配方括号里**任意一个**字符 |
| `^`（在字符集开头） | **取反**——匹配「不在集合里」的字符 |
| `0-9` `A-Z` `a-z` | 数字、大小写字母（保留） |
| `.` `_` `-` | 点、下划线、连字符（保留，因为 `test_a.py` 里有） |
| `+` | 量词，匹配**一个或多个**连续非法字符 |

整体意思：**匹配一串连续的「非字母数字、非 `. _ -`」字符**。`/`、`::`、`[`、`]`、`=`、空格、中文都会被匹配。

### 3.2 白名单而非黑名单

`[^合法字符]` 是「只保留白名单」，比「去掉特定非法字符」更安全——不用枚举所有操作系统的非法字符，新出现的怪字符自动被拦下。

### 3.3 `re.compile` 预编译

`_UNSAFE = re.compile(...)` 把模式编译成正则对象，模块加载时只做一次。后面每条用例都调 `safe_name`，反复 `.sub()` 不用重新解析模式，效率更高。模块级常量 + 下划线前缀表示「内部用」。

### 3.4 `_UNSAFE.sub("_", name)` 替换

编译对象的 `.sub(replacement, string)` 等价于 `re.sub(pattern, replacement, string)`，把匹配到的部分替换成 `replacement`（这里是 `"_"`）。

`+` 量词让**连续非法字符合并替换成一个** `_`，不会出现 `test__a`（两个下划线）：

```python
>>> _UNSAFE.sub("_", "tests/test_a.py::test_b[bw=20]")
'tests_test_a.py_test_b_bw_20_'      # 注意末尾多一个 _（来自 ]）
```

### 3.5 `.strip("_")` 去首尾下划线

末尾的 `]` 被替换成 `_`，所以要 strip 掉首尾下划线：

```python
>>> 'tests_test_a.py_test_b_bw_20_'.strip('_')
'tests_test_a.py_test_b_bw_20'
```

### 3.6 `cleaned or "case"` 空值兜底

输入全是非法字符（`///`、`!!!`、空串、纯中文）时，替换 + strip 后变成空字符串 `''`。空串不能当目录名，用 `or` 兜底返回 `"case"`：

| 输入 | 输出 | 原因 |
|---|---|---|
| `'///'` | `'case'` | 全非法 |
| `'!!!'` | `'case'` | 全非法 |
| `''` | `'case'` | 空 |
| `'测试用例中文'` | `'case'` | 中文不在白名单 |

## 4. 实测全表（已验证）

| 输入 `name` | `safe_name(name)` | 说明 |
|---|---|---|
| `tests/test_a.py::test_b[bw=20]` | `tests_test_a.py_test_b_bw_20` | `/` `::` `[` `]` `=` 全替换为 `_` |
| `test_demo.py::test_aclr[x=1]` | `test_demo.py_test_aclr_x_1` | 同上 |
| `n78_100mhz` | `n78_100mhz` | 全合法，原样返回 |
| `a..b` | `a..b` | 点是合法字符，保留 |
| `  spaced  ` | `spaced` | 空格被替换，首尾下划线被 strip |
| `///` | `case` | 全非法 → 兜底 |
| `''` | `case` | 空 → 兜底 |
| `测试用例中文` | `case` | 中文非法 → 兜底 |

这与 [test_artifacts.py#L12-L14](file:///d:/gitclone/rru-testkit/tests/test_artifacts.py#L12-L14) 的断言一致。

## 5. `re.sub` 通用用法

```python
re.sub(pattern, repl, string, count=0)
```

- `repl` 可以是**字符串**（`safe_name` 用的 `"_"`），也可以是**函数**——对每个匹配调用函数，返回值作为替换内容。
- `count` 限制替换次数，默认 `0` 表示全部替换。

函数替换的例子（把数字翻倍）：

```python
re.sub(r"\d+", lambda m: str(int(m.group()) * 2), "a1b2")   # → 'a2b4'
```

`m.group()` 拿到匹配到的文本，是做复杂清洗的常用手法。

## 6. 实践规则

1. 命名安全化用**白名单**（`[^合法字符]`），不要用黑名单，避免漏判。
2. 正则反复调用时用 `re.compile` 预编译，存模块级常量。
3. 替换后记得 `.strip()` 清理首尾的替换字符，否则目录名会带前后下划线。
4. 必须有空值兜底（`or "case"`），防止全非法输入产生空目录名。
5. 保留有意义的字符（如文件名里的 `.`），不要一刀切全删。

## 7. 验证命令

```bash
# safe_name 全量输入输出 + 正则 pattern + re.sub 原始替换
python -c "
from rru_testkit.report.artifacts import safe_name, _UNSAFE
cases = [
    'tests/test_a.py::test_b[bw=20]',
    'test_demo.py::test_aclr[x=1]',
    '///', '!!!', 'n78_100mhz', 'a..b', '  spaced  ', '', '测试用例中文',
]
for c in cases:
    print(repr(c), '->', repr(safe_name(c)))
print('pattern:', _UNSAFE.pattern)
print('原始替换(未strip):', repr(_UNSAFE.sub('_', 'tests/test_a.py::test_b[bw=20]')))
"
# 预期：
# 'tests/test_a.py::test_b[bw=20]' -> 'tests_test_a.py_test_b_bw_20'
# 'test_demo.py::test_aclr[x=1]' -> 'test_demo.py_test_aclr_x_1'
# '///' -> 'case'
# '!!!' -> 'case'
# 'n78_100mhz' -> 'n78_100mhz'
# 'a..b' -> 'a..b'
# '  spaced  ' -> 'spaced'
# '' -> 'case'
# '测试用例中文' -> 'case'
# pattern: [^0-9A-Za-z._-]+
# 原始替换(未strip): 'tests_test_a.py_test_b_bw_20_'
```

## 8. 一句话总结

`re.sub(pattern, repl, string)` 把匹配到的内容替换掉。`safe_name()` 用白名单正则 `[^0-9A-Za-z._-]+` 把 nodeid 里的非法字符替换成 `_`，再 `strip("_")` 去首尾、空值兜底成 `"case"`，得到一个跨平台都安全的目录名。
