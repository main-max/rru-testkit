# SCPI 与 IEEE 488.2：命令语法与错误队列

> 对应学习路线图 7.1 阶段 B「SCPI 与 IEEE 488.2（命令树、`*IDN?` / `*RST` / `*OPC?`、错误队列）」，掌握要求：能解释 5 条常用命令。
> 对应每日待办第 4 周 12-14。示例取自 `src/rru_testkit/instrument/base.py`。

## 1. 为什么先学 SCPI

RRU 测试要自动控制频谱仪、信号源、射频开关，这些仪器的通用控制语言就是 SCPI（Standard Commands for Programmable Instruments），它建立在 IEEE 488.2 公共命令的基础上。

SCPI 本质是**纯文本协议**：上位机发一行 ASCII 命令，仪器解析执行；查询命令再回一行文本。所以第一天的重点不是写代码，而是**看懂命令、分清设置与查询、知道错误去哪查**。

## 2. 设置命令 vs 查询命令

SCPI 用**结尾的问号**区分两类命令，这是最容易踩坑的地方：

| 类型 | 形态 | 是否回读 | 示例 |
|---|---|---|---|
| 设置（Set） | 命令 + 参数，**无问号** | 不返回任何内容 | `FREQ:CENT 3500MHz` |
| 查询（Query） | 命令 + **问号** | 返回一行文本 | `FREQ:CENT?` → `3500000000` |
| 公共命令 | `*` 开头 | 看有无问号 | `*RST`（设置）、`*IDN?`（查询） |

要点：

- 设置命令**没有回读**，所以「命令有没有生效」不能靠返回值判断，只能靠后续查询或**错误队列**（见第 5 节）。
- 参数与命令之间至少一个空格；带单位时可直接写 SI 后缀：`3500MHz`、`3.5GHz`、`100ms`。
- 命令大小写不敏感，`freq:cent` 与 `FREQ:CENT` 等价。

## 3. 命令树：冒号表示层级

SCPI 命令按树形组织，冒号表示下一层：

```
:SENSe
  └─ :FREQuency
       ├─ :CENTer    → :SENS:FREQ:CENT 3500MHz
       └─ :SPAN      → :SENS:FREQ:SPAN 100MHz
```

三条规则：

| 规则 | 说明 |
|---|---|
| 前导冒号 | 表示从根节点开始的**绝对路径**，如 `:SENS:FREQ:CENT` |
| 省略前导冒号 | 表示相对当前层级；多数仪器对常用节点也接受 `FREQ:CENT` 这类省略写法，具体以手册为准 |
| 短形式 / 长形式 | 手册里大写部分是短形式，如 `FREQuency` 的短形式是 `FREQ`，两者等价 |

同一行下发多条命令用分号 `;`，分号后的命令**相对当前路径**：

```
:SENS:FREQ:CENT 3500MHz;SPAN 100MHz
```

## 4. 五条常用命令（完成标准）

IEEE 488.2 规定了一组以 `*` 开头的公共命令，所有支持该标准的仪器都必须实现。能解释下面五条，就达到了今天的完成标准：

| 命令 | 类型 | 作用 | 典型返回 |
|---|---|---|---|
| `*IDN?` | 查询 | 读仪器身份：厂商、型号、序列号、固件版本 | `Rohde&Schwarz,FSW-26,100001,1.90` |
| `*RST` | 设置 | 复位到已知的出厂状态，常用于测试前初始化 | 无 |
| `*OPC?` | 查询 | 询问「之前的操作是否全部完成」，返回 1 表示已完成 | `1` |
| `*CLS` | 设置 | 清除状态寄存器与错误队列，常用于每次测试开始前清场 | 无 |
| `*ESR?` | 查询 | 读标准事件状态寄存器（按位含义，如命令错误、执行错误） | `0` / `32` 等整数 |

补充一条最常用的 SCPI 状态命令（不属于 IEEE 488.2，但每天都用）：

| 命令 | 类型 | 作用 | 典型返回 |
|---|---|---|---|
| `SYST:ERR?` | 查询 | 读错误队列的下一条记录，读完返回 `0,"No error"` | `-113,"Undefined header"` |

`*OPC?` 在测试里的价值：频谱仪做一次扫描要几十到几百毫秒，发完设置命令立刻查询会拿到旧数据。先发 `*OPC?` 再读回 `1`，等于「等这次操作真正做完」，这是后续做迹线采集的基础。

## 5. 错误队列：设置命令的「回执」

设置命令没有回读，语法错误、参数越界不会当场报错，而是**异步压入错误队列**。不读队列，你永远不知道命令被静默丢弃了。

机制：

1. 出错时仪器把 `代码,"描述"` 压入队列，**先进先出**；
2. `SYST:ERR?` 每读一次弹出一条；
3. 队列空时返回 `0,"No error"`，所以**循环读到 0 为止**。

常见错误码：

| 代码 | 含义 | 典型成因 |
|---|---|---|
| `-113` | Undefined header | 命令拼错，如 `FREQ:CENTR` |
| `-222` | Data out of range | 参数越界，如 SPAN 超过仪器上限 |
| `-100` | Command error | 命令语法错误 |

## 6. 本项目落点

[instrument/base.py](file:///d:/gitclone/rru-testkit/src/rru_testkit/instrument/base.py) 在原有骨架（`connect` / `query` / `measure_channel_power`）上补齐了设置与错误队列能力：

```python
def write(self, command: str) -> None:
    """下发设置类 SCPI（不带问号，无回读）。"""
    self._ensure_connected()

def identify(self) -> str:
    """读取仪器身份（*IDN?），用于确认连到了正确设备。"""
    return self.query("*IDN?").strip()

def error_queue(self) -> list[tuple[int, str]]:
    """读取并清空错误队列，直到 0,"No error"。"""
    errors: list[tuple[int, str]] = []
    for _ in range(100):
        code, message = self._parse_error(self.query("SYST:ERR?"))
        if code == 0:
            return errors
        errors.append((code, message))
    raise ScpiCommandError("错误队列读取次数超限", command="SYST:ERR?")
```

三个设计点：

| 设计 | 原因 |
|---|---|
| `write` 与 `query` 分开 | 对应设置/查询两种语义，业务代码不会误把设置命令当查询用 |
| `error_queue` 循环读到 0 | 队列可能积压多条，只读一次会漏 |
| 循环上限 100 | 仪器异常时防死循环，超限抛 `ScpiCommandError` |

## 7. 五个常见坑

1. **给设置命令加问号**：`FREQ:CENT 3500MHz?` 不是合法查询，会进错误队列。
2. **以为设置命令有返回**：设置命令的返回值是空字符串，不代表失败；要查错误队列。
3. **查询回读不 `strip()`**：仪器返回带 `\n`，直接转 `float` 会报 `ValueError`。
4. **错误队列不清空**：错误会累积，几分钟后看到的是历史遗留问题，定位会跑偏。测试开始前先 `*CLS` 或读空队列。
5. **单位写错**：`3500` 与 `3500MHz` 含义不同（前者按仪器默认单位，通常是 Hz），务必带单位。

## 8. 验证命令

以下命令均已实测，输出与下方一致：

```bash
# 1. 解析错误行（PowerShell 下整体用双引号包住，内部用单引号）
python -c "from rru_testkit.instrument.base import SpectrumAnalyzer as S; print(S._parse_error('-113,Undefined header')); print(S._parse_error('0,No error'))"

# 2. 跑仪器层单测（含身份读取与错误队列）
pytest tests/test_instrument.py -q
```

第 1 条实测输出：

```
(-113, 'Undefined header')
(0, 'No error')
```

第 2 条会覆盖 `identify` / `write` / `error_queue` 的正常与异常分支。

想离线回放整条错误队列，可用子类替换 `query`（推入代码即可运行）：

```python
from rru_testkit.instrument.base import SpectrumAnalyzer


class FakeAnalyzer(SpectrumAnalyzer):
    def __init__(self, replies: list[str]) -> None:
        super().__init__()
        self._connected = True
        self._replies = iter(replies)

    def query(self, command: str) -> str:
        return next(self._replies)


print(FakeAnalyzer(['-113,"Undefined header"', '-222,"Data out of range"', '0,"No error"']).error_queue())
print(FakeAnalyzer(['0,"No error"']).error_queue())
print(FakeAnalyzer(["Rohde&Schwarz,FSW-26,100001,1.90"]).identify())
```

实测输出：

```
[(-113, 'Undefined header'), (-222, 'Data out of range')]
[]
Rohde&Schwarz,FSW-26,100001,1.90
```

## 9. 一句话总结

SCPI 用**问号**区分设置与查询、用**冒号**表达命令树层级；`*IDN?` 认设备、`*RST` 复位、`*CLS` 清场、`*OPC?` 等操作完成、`*ESR?` 看状态；设置命令没有回执，**错误只能靠 `SYST:ERR?` 循环读到 `0,"No error"` 来兜底**。
