# 枚举与 `IntEnum`：以 `Bandwidth` 为例

> 对应学习路线图阶段一「枚举：`Enum` 与 `IntEnum`」。
> 示例取自 `src/rru_testkit/config/models.py`，本项目当前只有 `Bandwidth` 一个枚举。

## 1. 三个概念

| 概念 | 定义 | 本项目示例 |
|---|---|---|
| `Enum` | 普通枚举，成员值可以是任意类型 | 无（`power_class` 用的是 `Literal`，不是枚举） |
| `IntEnum` | 值为整数的枚举，成员本质上就是 `int` | `Bandwidth` |
| 枚举成员 | 枚举里的每一项 | `Bandwidth.BW20` |

`IntEnum` 继承自 `int`，所以它的成员**就是整数**：能跟整数比较、比大小、参与运算。这是它和普通 `Enum` 最关键的区别。

## 2. 本项目怎么用

### 2.1 定义 `Bandwidth`

[models.py#L13-L23](file:///d:/gitclone/rru-testkit/src/rru_testkit/config/models.py#L13-L23)

```python
from enum import IntEnum

class Bandwidth(IntEnum):
    """3GPP 信道带宽，单位 MHz。"""

    BW5 = 5
    BW10 = 10
    BW15 = 15
    BW20 = 20
    BW40 = 40
    BW60 = 60
    BW80 = 80
    BW100 = 100
```

把 3GPP 合法信道带宽列全，命名用 `BW` + 数值，一眼可读。

### 2.2 用在配置模型里

[models.py#L41](file:///d:/gitclone/rru-testkit/src/rru_testkit/config/models.py#L41)

```python
class Band(BaseModel):
    name: str = Field(pattern=r"^n\d{1,3}$")
    dl_mhz: tuple[float, float]
    bandwidths: list[Bandwidth] = Field(min_length=1)   # ← 类型是 Bandwidth
```

`bandwidths` 声明成 `list[Bandwidth]`，pydantic 会在加载时把 YAML 里的整数自动转成枚举。

### 2.3 YAML 里只写数字，代码里拿到枚举

[example.yaml](file:///d:/gitclone/rru-testkit/configs/example.yaml)

```yaml
bandwidths: [20, 40, 60, 80, 100]
```

加载后（实测）：

```python
>>> cfg = load_config("configs/example.yaml")
>>> b = cfg.models[0].bands[0]
>>> type(b.bandwidths[0]).__name__
'Bandwidth'
>>> [str(x) for x in b.bandwidths]
['Bandwidth.BW20', 'Bandwidth.BW40', 'Bandwidth.BW60', 'Bandwidth.BW80', 'Bandwidth.BW100']
```

YAML 里存的是 `20`，代码里拿到的是 `Bandwidth.BW20`——这就是**数据与代码分离**：配置文件只存数字，业务代码拿到强类型枚举。

## 3. `IntEnum` 的三个关键能力

### 3.1 可以直接当整数用（实测）

```python
>>> Bandwidth.BW20 == 20
True
>>> Bandwidth.BW100 > Bandwidth.BW20
True
>>> Bandwidth.BW20 + 5
25
```

配 SCPI 时不用 `.value` 转换，直接：

```python
sa.query(f"FREQ:SPAN {Bandwidth.BW100} MHz")
```

### 3.2 类型安全：非法值自动被拒（实测）

YAML 或代码里写个 3GPP 没有的带宽（如 `25`），pydantic 直接抛 `ValidationError`，不会让非法值混进配置：

```python
>>> M(bw=25)   # M.bw: Bandwidth
ValidationError
```

这是用枚举而不是裸 `int` 的最大收益——**编译期（加载期）就拦住非法值**。

### 3.3 `IntEnum` vs 普通 `Enum`（实测对比）

```python
>>> from enum import Enum
>>> class Color(Enum):
...     RED = 1
>>> Color.RED == 1          # 普通 Enum：False
False
>>> Bandwidth.BW20 == 20    # IntEnum：True
True
```

| | 普通 `Enum` | `IntEnum` |
|---|---|---|
| 成员值类型 | 任意 | 必须是 `int` |
| 跟整数比较 | `Color.RED == 1` → **False** | `Bandwidth.BW20 == 20` → **True** |
| 排序 / 运算 | 不能 | 能（`>`、`+` 等） |
| 适用场景 | 状态、类别（不参与计算） | 带宽、端口号、超时秒数等**有数值意义**的量 |

## 4. 什么时候用 `IntEnum`，什么时候用 `Literal`

本项目里 `bandwidths` 用 `IntEnum`，`power_class` 用 `Literal["low","medium","high"]`，两者都能做类型校验，区别在：

| | `IntEnum` | `Literal` |
|---|---|---|
| 成员 | 有名字（`Bandwidth.BW100`） | 只是字符串值（`"high"`） |
| 能否运算 | 能（是 int） | 不能 |
| 适合 | 有数值含义、要参与计算 | 纯类别标签、无数值含义 |
| 本项目 | 带宽（要算频率、配仪器） | 功率等级（只做标签分类） |

一句话：**要拿它当数字算就用 `IntEnum`，只是个分类标签就用 `Literal`。**

## 5. 实践规则

1. 枚举成员命名用「前缀 + 数值/含义」，如 `BW20`，不要裸写 `A`、`B`。
2. `IntEnum` 的值必须有真实数值意义（带宽 MHz、端口号、超时秒），别拿它装字符串状态。
3. 让 pydantic 自动转换：字段类型写枚举类，YAML 里写整数即可，不要在业务代码里手动 `Bandwidth(x)`。
4. 非法值依赖 pydantic 拒绝，不要自己写 `if bw not in [...]` 判断。

## 6. 验证命令

```bash
# 1. IntEnum 可当整数用 + pydantic 自动转枚举
python -c "from rru_testkit.config.models import Bandwidth, load_config; print('BW20==20:', Bandwidth.BW20==20); print('BW100>BW20:', Bandwidth.BW100>Bandwidth.BW20); print('BW20+5:', Bandwidth.BW20+5); cfg=load_config('configs/example.yaml'); b=cfg.models[0].bands[0]; print('type:', type(b.bandwidths[0]).__name__); print('members:', [str(x) for x in b.bandwidths])"
# 预期：True / True / 25 / Bandwidth / ['Bandwidth.BW20', ...]

# 2. 非法值被拒 + Enum 与 IntEnum 对比
python -c "
from pydantic import BaseModel
from rru_testkit.config.models import Bandwidth
class M(BaseModel):
    bw: Bandwidth
try:
    M(bw=25)
except Exception as e:
    print('25 rejected:', type(e).__name__)
from enum import Enum
class Color(Enum):
    RED=1
print('普通 Enum Color.RED==1:', Color.RED==1)
print('IntEnum Bandwidth.BW20==20:', Bandwidth.BW20==20)
"
# 预期：25 rejected: ValidationError / False / True
```

## 7. 一句话总结

`IntEnum` = 值为整数的枚举，成员就是 `int`。项目里用 `Bandwidth` 把 3GPP 合法带宽列全，YAML 写数字、pydantic 自动转枚举——既拦住非法值，又能直接当数字参与计算和配仪器。
