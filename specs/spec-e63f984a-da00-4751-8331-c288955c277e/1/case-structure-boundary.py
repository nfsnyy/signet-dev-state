"""case-structure-boundary：AC-04/AC-05 Web 与领域服务模块边界及禁止反向依赖
（must-not，现行即绿——实现期不得破坏）。

结构探针（对 SIGNET_PLATFORM_REPO 下 aidev/web/*.py、aidev/service*.py 做静态
import 图分析，不执行被测代码）：
  1. 反向依赖禁令：任何 aidev.service 模块（service.py 或 service 包内模块）
     不得 import 任何 aidev.web 模块（领域服务不得依赖 Web 层）；
  2. aidev.web 子模块导入图无环；
  3. aidev.service 子模块导入图无环；
  4. Web 与领域服务的模块边界职责：web 子模块不得定义领域服务公开函数
     （SERVICE_PUBLIC_SIGNATURES 钉名清单中的任何名字不得由 aidev.web.*
     模块实现，防止搬文件时落错层）。
"""
import ast
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import (  # noqa: E402
    SERVICE_PUBLIC_SIGNATURES, platform_root, report,
)

STDLIB_PREFIXES = ("os", "sys", "re", "json", "time", "hashlib", "shutil", "tempfile",
                   "subprocess", "argparse", "secrets", "string", "datetime", "pathlib",
                   "urllib", "functools", "itertools", "collections", "typing", "enum",
                   "base64", "hmac", "html", "random", "threading", "asyncio", "inspect",
                   "importlib", "contextlib", "dataclasses", "io", "abc", "copy", "warnings")


def module_dots(path, root):
    """aidev/web/app.py -> aidev.web.app；aidev/service/x.py -> aidev.service.x。"""
    relative = path.relative_to(root).with_suffix("")
    return ".".join(relative.parts)


def resolve_from(base, level, module, names):
    """把 ImportFrom 解析成被导入模块点名的候选集合（只关心 aidev 内部）。"""
    if level == 0:
        return {module} if module else set()
    anchor = base.split(".")
    if level > len(anchor):
        return set()
    prefix = anchor[: len(anchor) - level]
    if module:
        prefix = prefix + module.split(".")
    candidates = {".".join(prefix)}
    for name in names or []:
        candidates.add(".".join(prefix + [name]))
    return candidates


def import_edges(path, dot):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    edges = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                edges.add((dot, alias.name))
        elif isinstance(node, ast.ImportFrom):
            names = [alias.name for alias in node.names]
            for target in resolve_from(dot, node.level or 0, node.module, names):
                edges.add((dot, target))
    return edges


def collect_scope_modules(root):
    web_root = root / "aidev" / "web"
    files = list(web_root.glob("*.py"))
    service_file = root / "aidev" / "service.py"
    if service_file.is_file():
        files.append(service_file)
    service_pkg = root / "aidev" / "service"
    if service_pkg.is_dir():
        files.extend(service_pkg.glob("*.py"))
    return files


def in_service(dot):
    return dot == "aidev.service" or dot.startswith("aidev.service.")


def in_web(dot):
    return dot == "aidev.web" or dot.startswith("aidev.web.")


def internal(dot, root):
    if not dot or dot.split(".")[0] in STDLIB_PREFIXES:
        return False
    parts = dot.split(".")
    return parts[:2] == ["aidev", "web"] or parts[:2] == ["aidev", "service"] \
        or dot == "aidev" or dot.startswith("aidev.")


def find_cycle(dots, edges):
    graph = {dot: set() for dot in dots}
    for src, dst in edges:
        if src in graph and dst in graph:
            graph[src].add(dst)
    visiting, done = set(), set()
    stack = []

    def visit(node):
        if node in done:
            return None
        if node in visiting:
            idx = stack.index(node)
            return stack[idx:] + [node]
        visiting.add(node)
        stack.append(node)
        for nxt in graph[node]:
            cycle = visit(nxt)
            if cycle:
                return cycle
        stack.pop()
        visiting.discard(node)
        done.add(node)
        return None

    for dot in sorted(graph):
        cycle = visit(dot)
        if cycle:
            return cycle
    return None


def main():
    started = time.monotonic()
    failures = []
    root = platform_root()
    files = collect_scope_modules(root)
    if not bool(files):
        failures.append("未发现任何 aidev/web 或 aidev/service 模块（探针空转）")
        return report(False, failures, started)

    dots = {module_dots(path, root) for path in files}
    edges = set()
    for path in files:
        edges |= import_edges(path, module_dots(path, root))

    # 1. 反向依赖：service -> web 一律禁止（含 from x import 再导出形态）
    reverse = sorted({f"{src} -> {dst}" for src, dst in edges
                      if in_service(src) and in_web(dst)})
    if not bool(not reverse):
        failures.append(f"领域服务反向依赖 Web 层: {reverse[:5]}")

    # 2/3. 子图无环（内部边才参与）
    internal_edges = {(s, d) for s, d in edges if internal(d, root)}
    web_cycle = find_cycle({d for d in dots if in_web(d)}, internal_edges)
    if not bool(web_cycle is None):
        failures.append(f"aidev.web 子模块导入环: {' -> '.join(web_cycle)}")
    service_cycle = find_cycle({d for d in dots if in_service(d)}, internal_edges)
    if not bool(service_cycle is None):
        failures.append(f"aidev.service 子模块导入环: {' -> '.join(service_cycle)}")

    # 4. 领域函数不得由 web 层实现
    sys.path.insert(0, str(root))
    misplaced = []
    try:
        import aidev.web  # noqa: F401
        for name in SERVICE_PUBLIC_SIGNATURES:
            for module_name, module in list(sys.modules.items()):
                if not (module_name.startswith("aidev.web") and module):
                    continue
                candidate = vars(module).get(name)
                func_module = getattr(candidate, "__module__", None)
                if callable(candidate) and func_module and func_module.startswith("aidev.web"):
                    misplaced.append(f"{module_name}.{name} (实现于 {func_module})")
    finally:
        while str(root) in sys.path:
            sys.path.remove(str(root))
    if not bool(not misplaced):
        failures.append(f"Web 层实现了领域服务函数: {sorted(set(misplaced))[:5]}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
