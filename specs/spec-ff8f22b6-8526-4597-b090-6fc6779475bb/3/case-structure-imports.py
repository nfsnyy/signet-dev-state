"""case-structure-imports：AC-02/AC-04/AC-05 公开导入兼容与兼容面无自有实现
（must，目标形态案——起草期红为规格目标，模块化完成后转绿）。

结构探针：
  1. aidev.web.app.create_app 可导入且可调用；
  2. aidev.service 全部 55 个公开函数可导入、可调用，且 inspect.signature
     与基线钉名签名逐一相等（签名兼容=行为契约入口兼容）；
  3. 兼容面纯洁：aidev.service 的落盘文件（service.py 或 service/__init__.py）
     不得定义任何顶层函数/类——公开名必须全部重导出自实现子模块，防止兼容
     适配层堆积重复实现；
  4. 公开名实现位置不在兼容面自身：每个公开函数的 __module__ 不得是
     "aidev.service"；
  5. 下游消费方导入链完好：aidev.lifecycle / aidev.specs / aidev.vetoes /
     aidev.web.server（它们各自 from .service import ... 的名字必须可解析）。
"""
import ast
import importlib.util
import inspect
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import SERVICE_PUBLIC_SIGNATURES, load_aidev, report  # noqa: E402


def surface_file(aidev):
    """定位 aidev.service 兼容面落盘文件（模块或包 __init__）。"""
    spec = importlib.util.find_spec("aidev.service")
    if spec is None:
        return None
    if spec.submodule_search_locations:
        return Path(spec.submodule_search_locations[0]) / "__init__.py"
    return Path(spec.origin)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()

    # 1. create_app 导入兼容
    from aidev.web.app import create_app
    if not bool(callable(create_app)):
        failures.append("aidev.web.app.create_app 不可调用")

    # 2+4. service 公开名导入、签名与实现位置
    import aidev.service as service_module
    implementing_modules = set()
    for name, pinned in SERVICE_PUBLIC_SIGNATURES.items():
        func = getattr(service_module, name, None)
        if not bool(callable(func)):
            failures.append(f"aidev.service.{name} 缺失或不可调用")
            continue
        actual = str(inspect.signature(func))
        if not bool(actual == pinned):
            failures.append(f"aidev.service.{name} 签名漂移: {actual} != {pinned}")
        owner = getattr(func, "__module__", None)
        if not bool(owner and owner != "aidev.service"):
            failures.append(f"aidev.service.{name} 由兼容面自身实现({owner})，须重导出自子模块")
        elif owner:
            implementing_modules.add(owner)
    if not bool(len(implementing_modules) >= 3):
        failures.append(
            f"领域服务须按函数群拆分为多个模块，实际实现模块仅 {len(implementing_modules)} 个: {sorted(implementing_modules)[:5]}")

    # 3. 兼容面无自有实现
    path = surface_file(aidev)
    if path is None or not path.is_file():
        failures.append("aidev.service 兼容面落盘文件不存在")
    else:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        own = [n.name for n in tree.body
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        if not bool(not own):
            failures.append(f"兼容面定义了自有实现: {own[:8]}")

    # 5. 下游消费方导入链
    for module_name in ("aidev.lifecycle", "aidev.specs", "aidev.vetoes", "aidev.web.server"):
        try:
            __import__(module_name)
        except Exception as error:  # noqa: BLE001 - 需诊断信息
            failures.append(f"{module_name} 导入失败: {type(error).__name__}: {error}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
