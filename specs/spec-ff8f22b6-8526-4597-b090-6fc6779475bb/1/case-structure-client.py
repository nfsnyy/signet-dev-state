"""case-structure-client：AC-02/AC-05 客户端公开导入兼容、兼容面无自有实现与
薄壳运行时约束（must，目标形态案——起草期红为规格目标，模块化完成后转绿）。

结构探针：
  1. signet_client 全部 34 个公开名（含 ClientInputError/ServiceUnavailable 两类）
     可导入，且 inspect.signature 与基线钉名签名逐一相等——run 与 local_git_ship
     为入口脚本与 T18 冻结案直接消费的钉名；
  2. 兼容面纯洁：signet_client 的落盘文件（signet_client.py 或
     signet_client/__init__.py）不得定义任何顶层函数/类——公开名必须全部
     重导出自实现子模块；
  3. 公开名实现位置不在兼容面自身：每个钉名函数的 __module__ 不得是
     "signet_client"；实现模块数 >= 3（REQ-3 六职责域：HTTP 与配置 / 登录凭据
     与 SIGT / workspace 投影与任务材料 / agent·operator 请求构造 / CLI parser
     与命令分发 / 内置项目旧 local ship 兼容面）；
  4. 薄壳运行时约束：signet_client 兼容面及全部子模块只 import 标准库——
     不得 import aidev 的任何子模块（客户端不得依赖服务端业务模块），也不得
     import 任何第三方包；
  5. 入口脚本薄壳保持：aidev-agent.py / aidev-operator.py 仍以
     "from signet_client import run" 取得入口（源码钉名探针），且
     run("agent")/run("operator") 可调用。
"""
import ast
import importlib.util
import inspect
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t21_common import (  # noqa: E402
    CLIENT_PUBLIC_SIGNATURES, entry_scripts_dir, load_client, report,
)


def surface_file(root):
    """定位 signet_client 兼容面落盘文件（模块或包 __init__）。"""
    spec = importlib.util.find_spec("signet_client")
    if spec is None:
        return None
    if spec.submodule_search_locations:
        return Path(spec.submodule_search_locations[0]) / "__init__.py"
    return Path(spec.origin)


def client_module_files(root):
    """signet_client 兼容面与全部子模块落盘文件。"""
    files = []
    single = root / "signet_client.py"
    if single.is_file():
        files.append(single)
    package = root / "signet_client"
    if package.is_dir():
        files.extend(sorted(package.glob("*.py")))
    return files


def import_roots(path):
    """静态提取一个 .py 文件的全部 import 根名（含 from x import y 形态）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue  # 包内相对导入，非外部依赖
            if node.module:
                roots.add(node.module.split(".")[0])
    return roots


def main():
    started = time.monotonic()
    failures = []
    client = load_client()
    root = entry_scripts_dir()

    # 1+3. 公开名导入、签名与实现位置
    implementing_modules = set()
    for name, pinned in CLIENT_PUBLIC_SIGNATURES.items():
        func = getattr(client, name, None)
        if not bool(callable(func)):
            failures.append(f"signet_client.{name} 缺失或不可调用")
            continue
        actual = str(inspect.signature(func))
        if not bool(actual == pinned):
            failures.append(f"signet_client.{name} 签名漂移: {actual} != {pinned}")
        owner = getattr(func, "__module__", None)
        if not bool(owner and owner != "signet_client"):
            failures.append(f"signet_client.{name} 由兼容面自身实现({owner})，须重导出自子模块")
        elif owner:
            implementing_modules.add(owner)
    if not bool(len(implementing_modules) >= 3):
        failures.append(
            f"客户端须按职责拆分为多个模块，实际实现模块仅 {len(implementing_modules)} 个: {sorted(implementing_modules)[:5]}")

    # 2. 兼容面无自有实现
    path = surface_file(root)
    if path is None or not path.is_file():
        failures.append("signet_client 兼容面落盘文件不存在")
    else:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        own = [n.name for n in tree.body
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        if not bool(not own):
            failures.append(f"兼容面定义了自有实现: {own[:8]}")

    # 4. 薄壳运行时约束：仅标准库、零 aidev 依赖
    files = client_module_files(root)
    if not bool(files):
        failures.append("未发现 signet_client 兼容面或子模块文件（探针空转）")
    stdlib = set(getattr(sys, "stdlib_module_names", ()))
    for file_path in files:
        for top in sorted(import_roots(file_path)):
            if not bool(top in stdlib):
                failures.append(
                    f"{file_path.name} import 非标准库模块: {top}（客户端薄壳运行时约束违反）")

    # 5. 入口脚本薄壳保持
    for script in ("aidev-agent.py", "aidev-operator.py"):
        script_path = root / script
        if not script_path.is_file():
            failures.append(f"入口脚本缺失: {script}")
            continue
        text = script_path.read_text(encoding="utf-8")
        if not bool("from signet_client import run" in text):
            failures.append(f"{script} 不再以 from signet_client import run 取得入口")
    if not bool(callable(getattr(client, "run", None))):
        failures.append("signet_client.run 不可调用")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
