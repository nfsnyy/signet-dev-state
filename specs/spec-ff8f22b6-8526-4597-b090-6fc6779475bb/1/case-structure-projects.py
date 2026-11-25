"""case-structure-projects：AC-01/AC-05 项目域公开导入兼容与兼容面无自有实现
（must，目标形态案——起草期红为规格目标，模块化完成后转绿）。

结构探针：
  1. aidev.projects 全部 46 个公开函数 + 2 个测试消费私有名（48 个钉名）可导入、
     可调用，且 inspect.signature 与基线钉名签名逐一相等；
  2. 兼容面附属属性在位：run_git（自 gitrepo 重导出）、subprocess 模块属性
     （tests 以 mock.patch("aidev.projects.subprocess.run") 钉名消费）、
     GIT_IDENTITY 常量；
  3. 兼容面纯洁：aidev.projects 的落盘文件（projects.py 或 projects/__init__.py）
     不得定义任何顶层函数/类——公开名必须全部重导出自实现子模块，防止兼容
     适配层堆积重复实现；
  4. 公开名实现位置不在兼容面自身：每个钉名函数的 __module__ 不得是
     "aidev.projects"；
  5. 实现模块数 >= 3（REQ-3 四职责域：注册表与生命周期 / Git 凭据与 askpass /
     服务端克隆 fetch 整合同步 / 项目引导骨架与初始化）；
  6. 下游消费方导入链完好：aidev.codeflow / aidev.gitrepo / aidev.lifecycle /
     aidev.service.claims / aidev.web.context / aidev.web.routes_projects
     （它们各自 from . import projects / from .. import projects 的名字必须可解析）。
"""
import ast
import importlib.util
import inspect
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t21_common import PROJECTS_PUBLIC_SIGNATURES, load_aidev, report  # noqa: E402


def surface_file():
    """定位 aidev.projects 兼容面落盘文件（模块或包 __init__）。"""
    spec = importlib.util.find_spec("aidev.projects")
    if spec is None:
        return None
    if spec.submodule_search_locations:
        return Path(spec.submodule_search_locations[0]) / "__init__.py"
    return Path(spec.origin)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()

    # 1+4. projects 公开名导入、签名与实现位置
    import aidev.projects as projects_module
    implementing_modules = set()
    for name, pinned in PROJECTS_PUBLIC_SIGNATURES.items():
        func = getattr(projects_module, name, None)
        if not bool(callable(func)):
            failures.append(f"aidev.projects.{name} 缺失或不可调用")
            continue
        actual = str(inspect.signature(func))
        if not bool(actual == pinned):
            failures.append(f"aidev.projects.{name} 签名漂移: {actual} != {pinned}")
        owner = getattr(func, "__module__", None)
        if not bool(owner and owner != "aidev.projects"):
            failures.append(f"aidev.projects.{name} 由兼容面自身实现({owner})，须重导出自子模块")
        elif owner:
            implementing_modules.add(owner)

    # 2. 兼容面附属属性（tests 钉名消费形态）
    if not bool(getattr(projects_module, "subprocess", None) is subprocess):
        failures.append("aidev.projects.subprocess 模块属性缺失（mock.patch 兼容面破坏）")
    run_git = getattr(projects_module, "run_git", None)
    if not bool(callable(run_git)):
        failures.append("aidev.projects.run_git 重导出缺失（tests 钉名消费）")
    if not bool(isinstance(getattr(projects_module, "GIT_IDENTITY", None), tuple)):
        failures.append("aidev.projects.GIT_IDENTITY 常量缺失（codeflow 钉名消费）")

    # 5. 实现模块数
    if not bool(len(implementing_modules) >= 3):
        failures.append(
            f"项目域须按职责拆分为多个模块，实际实现模块仅 {len(implementing_modules)} 个: {sorted(implementing_modules)[:5]}")

    # 3. 兼容面无自有实现
    path = surface_file()
    if path is None or not path.is_file():
        failures.append("aidev.projects 兼容面落盘文件不存在")
    else:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        own = [n.name for n in tree.body
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        if not bool(not own):
            failures.append(f"兼容面定义了自有实现: {own[:8]}")

    # 6. 下游消费方导入链
    for module_name in ("aidev.codeflow", "aidev.gitrepo", "aidev.lifecycle",
                        "aidev.service.claims", "aidev.web.context", "aidev.web.routes_projects"):
        try:
            __import__(module_name)
        except Exception as error:  # noqa: BLE001 - 需诊断信息
            failures.append(f"{module_name} 导入失败: {type(error).__name__}: {error}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
