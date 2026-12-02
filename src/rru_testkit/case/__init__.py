"""用例层：数据驱动的用例定义、加载与检查注册。"""

from rru_testkit.case.checks import CHECKS, CheckFn
from rru_testkit.case.loader import load_cases
from rru_testkit.case.models import CaseSpec

__all__ = ["CHECKS", "CaseSpec", "CheckFn", "load_cases"]
