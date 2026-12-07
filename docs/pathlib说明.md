# pathlib 路径操作：以 `report/artifacts.py` 为例

> 对应学习路线图阶段一「`pathlib` 路径操作」，掌握要求：熟练。
> 示例取自 `src/rru_testkit/report/artifacts.py`。

## 1. 是什么

`pathlib` 是 Python 3.4+ 引入的**面向对象路径库**，核心是 `Path` 类。它把「路径字符串」变成「路径对象」，拼接、创建、读写、遍历都用方法调用，替代老式的 `os.path.join` / `open()` / `os.makedirs`。

最大好处：**跨平台**——用 `/` 拼接，Windows 自动变 `\`、Linux 变 `/`，一套代码到处跑。

## 2. 本项目怎么用

### 2.1 运行批次 / 用例两级目录

[artifacts.py#L69-L77](file:///d:/gitclone/rru-testkit/src/rru_testkit/report/artifacts.py#L69-L77)

```python
class ArtifactStore:
    def __init__(self, root: str | Path = "artifacts", run_id: str | None = None) -> None:
        self.run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
        self.root = Path(root) / self.run_id          # ① 字符串转 Path + 拼接

    def case(self, name: str) -> CaseArtifacts:
        return CaseArtifacts(self.root / safe_name(name))   # ② 再拼一级用例目录
```

`Path(root) / self.run_id / safe_name(name)` 拼出 `artifacts/20261207-100000/test_aclr_n78/`，每一级都是 `Path` 对象。

### 2.2 目录一创建就就位

[artifacts.py#L34-L36](file:///d:/gitclone/rru-testkit/src/rru_testkit/report/artifacts.py#L34-L36)

```python
def __init__(self, directory: Path) -> None:
    self.directory = directory
    directory.mkdir(parents=True, exist_ok=True)   # 建多级目录，已存在不报错
```

对象构造时把目录建好，后面写文件不用再判断存不存在。

### 2.3 三种写文件，一行搞定

[artifacts.py#L38-L54](file:///d:/gitclone/rru-testkit/src/rru_testkit/report/artifacts.py#L38-L54)

```python
def save_text(self, filename, content):
    path = self.directory / filename
    path.write_text(content, encoding="utf-8")     # 文本 / CSV / 日志
    return path

def save_bytes(self, filename, data):
    path = self.directory / filename
    path.write_bytes(data)                         # PNG 截图、二进制原始数据
    return path

def save_json(self, filename, payload):
    path = self.directory / filename
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return path
```

`save_text` / `save_bytes` 都是 `self.directory / filename` 拼出路径，再调 `Path` 的写入方法。读的对称写法在 [models.py#L84](file:///d:/gitclone/rru-testkit/src/rru_testkit/config/models.py#L84)：`Path(path).read_text(encoding="utf-8")`。

## 3. 关键点拆解

### 3.1 `/` 拼接路径（最核心）

`Path` 重载了 `/` 运算符，拼接像写路径一样自然（实测，Windows 下自动用 `\`）：

```python
>>> Path('artifacts') / 'run-001'
artifacts\run-001
```

比老式 `os.path.join('artifacts', 'run-001')` 更直观，且能连续拼：`root / run_id / case_name`。

### 3.2 `mkdir(parents=True, exist_ok=True)` 两个参数缺一不可

- `parents=True`：父目录不存在也一起建（等价 Linux 的 `mkdir -p`）。没有它，多级路径 `a/b/c` 会报错。
- `exist_ok=True`：目录已存在不抛 `FileExistsError`。没有它，同一个用例目录建第二次就崩。

### 3.3 读写都显式指定 `encoding="utf-8"`

```python
path.write_text(content, encoding="utf-8")
path.read_text(encoding="utf-8")
```

**Windows 默认编码是 GBK**，不写 `encoding` 中文会乱码。这是本项目跨平台的关键细节。

### 3.4 `Path(str | Path)` 宽进

`ArtifactStore.__init__` 的 `root: str | Path` 允许调用方传字符串或 `Path` 对象，`Path(root)` 统一接住——`Path(Path对象)` 是幂等的，不会套娃，接口不挑类型。

## 4. pathlib 常用 API 清单（熟练需掌握）

路线图要求「熟练」，artifacts.py 用到的是子集，完整常用清单：

| 分类 | API | 作用 | 实测值 |
|---|---|---|---|
| 构造 | `Path('a/b')` | 字符串转 Path | — |
| 拼接 | `p / 'c'` | 路径拼接 | `artifacts\run-001` |
| 属性 | `p.name` | 文件名（含后缀） | `x.txt` |
| | `p.stem` | 文件名（不含后缀） | `x` |
| | `p.suffix` | 后缀 | `.txt` |
| | `p.parent` | 父目录 | `b` |
| 判断 | `p.exists()` | 是否存在 | `True` |
| | `p.is_file()` | 是不是文件 | `True` |
| | `p.is_dir()` | 是不是目录 | `True` |
| 读写 | `p.read_text(encoding=)` | 读文本（一行） | `hello` |
| | `p.write_text(s, encoding=)` | 写文本（一行） | — |
| | `p.write_bytes(b)` | 写二进制 | — |
| 目录 | `p.mkdir(parents=, exist_ok=)` | 建目录 | artifacts 用了 |
| | `p.iterdir()` | 遍历子项（迭代器） | — |
| | `p.glob('*.json')` | 通配匹配 | `['b']` |
| 转换 | `p.resolve()` | 转绝对路径 | `...\a\b\x.txt` |
| | `p.with_suffix('.log')` | 改后缀 | 常用 |

## 5. 对比老式 `os` 写法

| 操作 | 老式 `os` / `os.path` | `pathlib` |
|---|---|---|
| 拼接 | `os.path.join(root, run_id, case)` | `root / run_id / case` |
| 建多级目录 | `os.makedirs(p, exist_ok=True)` | `p.mkdir(parents=True, exist_ok=True)` |
| 写文件 | `with open(p,'w',encoding='utf-8') as f: f.write(s)` | `p.write_text(s, encoding='utf-8')` |
| 判断存在 | `os.path.exists(p)` | `p.exists()` |
| 取后缀 | `os.path.splitext(p)[1]` | `p.suffix` |

pathlib 优势：**链式调用、跨平台、不用记一堆 `os.path.xxx` 函数**，路径操作集中在一个对象上。现在 Python 新项目默认用 pathlib。

## 6. 实践规则

1. 路径拼接用 `/`，不要用字符串 `+` 或 `os.path.join`。
2. `mkdir` 建多级目录时，`parents=True` 和 `exist_ok=True` 一起写。
3. 读写文本**始终显式指定** `encoding="utf-8"`，否则 Windows 下中文乱码。
4. 接口参数类型写 `str | Path`，用 `Path(x)` 统一接住，让调用方传字符串或对象都行。
5. 只需要判断/属性/读写时用 `Path`，不要为用而用——简单文件存在性判断也可以直接 `Path(p).exists()`。

## 7. 验证命令

```bash
# 1. pathlib 基础：拼接 / mkdir / 读写 / 属性 / 判断 / glob / resolve
python -c "
from pathlib import Path
import tempfile
root = Path(tempfile.mkdtemp())
print('拼接:', Path('artifacts') / 'run-001')
d = root / 'a' / 'b'
d.mkdir(parents=True, exist_ok=True)
f = d / 'x.txt'
f.write_text('hello', encoding='utf-8')
print('exists:', f.exists(), '| read:', f.read_text(encoding='utf-8'))
print('name:', f.name, '| stem:', f.stem, '| suffix:', f.suffix, '| parent:', f.parent.name)
print('is_file:', f.is_file(), '| is_dir:', d.is_dir())
print('glob:', [x.name for x in d.parent.glob('*')])
print('resolve 尾部:', str(f.resolve()).split('Temp')[-1])
"
# 预期：artifacts\run-001 / exists:True read:hello / name:x.txt stem:x suffix:.txt parent:b
#       is_file:True is_dir:True / glob:['b'] / resolve 尾部:\...\a\b\x.txt

# 2. artifacts.py 实际行为：safe_name + 写文件 + 两级目录
python -c "
import tempfile
from pathlib import Path
from rru_testkit.report.artifacts import safe_name, CaseArtifacts, ArtifactStore
print('safe_name:', repr(safe_name('test_demo.py::test_aclr[x=1]')), repr(safe_name('!!!')))
d = Path(tempfile.mkdtemp()) / 'case1'
ca = CaseArtifacts(d)
ca.save_text('trace.csv', 'offset,aclr\n10,47.2\n')
ca.save_bytes('shot.png', b'\x89PNG')
ca.save_json('result.json', {'ok': False})
print('目录文件:', sorted(p.name for p in d.iterdir()))
store = ArtifactStore(root=tempfile.mkdtemp(), run_id='build-42')
sub = store.case('test_aclr[n78]')
print('case目录:', sub.directory.name, '| 批次:', store.root.name)
"
# 预期：safe_name: 'test_demo.py_test_aclr_x_1' 'case'
#       目录文件: ['result.json', 'shot.png', 'trace.csv']
#       case目录: test_aclr_n78 | 批次: build-42
```

> 第 1 条的 `resolve` 前缀是临时目录（每次不同），只有尾部 `\a\b\x.txt` 是确定的；第 2 条全部输出确定。

## 8. 一句话总结

`pathlib.Path` 把路径当对象：`/` 拼接跨平台、`mkdir(parents=True, exist_ok=True)` 建目录、`write_text` / `read_text` 一行读写且必须带 `encoding="utf-8"`。artifacts.py 用它完成了「运行批次 / 用例」两级目录的创建与文件写入，是 pathlib 在测试框架里的典型用法。
