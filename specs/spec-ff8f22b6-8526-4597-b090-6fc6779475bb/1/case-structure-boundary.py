"""case-structure-boundary：AC-04/AC-05 模块边界与禁止反向依赖（must-not，
现行即绿——实现期不得破坏；T20 同名案的 T21 探针全集保持版）。

与 T20 原案的关系：保留 T20 探针全集（service↛web 反向边为零、web 子图无环、
service 子图无环、领域服务公开函数不得由 web 模块实现），并按 REQ-3 新增
projects 与 signet_client 边界探针。

结构探针（对 SIGNET_PLATFORM_REPO 下 aidev/web/*.py、aidev/service*.py、
aidev/projects*.py、signet_client*.py 及全 aidev 包做静态 import 图分析，
不执行被测代码）：
  1. 反向依赖禁令（T20 保持）：任何 aidev.service 模块不得 import 任何
     aidev.web 模块；
  2. 子图无环（T20 保持 + T21 扩展）：aidev.web / aidev.service /
     aidev.projects / signet_client 各自子模块导入图无环；
  3. 领域函数落层（T20 保持 + T21 扩展）：SERVICE_PUBLIC_SIGNATURES 与
     PROJECTS_PUBLIC_SIGNATURES 钉名函数不得由 aidev.web.* 模块实现；
  4. 项目域边界（T21 新增）：任何 aidev.projects 模块不得 import
     aidev.web.* 或 aidev.service.*（项目域不得依赖 Web 层与领域服务层）；
  5. 客户端薄壳边界（T21 新增）：任何 signet_client 模块不得 import 任何
     aidev.* 模块（客户端不得依赖服务端业务模块）；任何 aidev.* 模块不得
     import signet_client（服务端不得依赖 CLI 客户端）。
"""
import ast
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import SERVICE_PUBLIC_SIGNATURES  # noqa: E402
from case_t21_common import PROJECTS_PUBLIC_SIGNATURES, platform_root, report  # noqa: E402

STDLIB_PREFIXES = ("os", "sys", "re", "json", "time", "hashlib", "shutil", "tempfile",
                   "subprocess", "argparse", "secrets", "string", "datetime", "pathlib",
                   "urllib", "functools", "itertools", "collections", "typing", "enum",
                   "base64", "hmac", "html", "random", "threading", "asyncio", "inspect",
                   "importlib", "contextlib", "dataclasses", "io", "abc", "copy", "warnings")


def module_dots(path, root):
    """aidev/web/app.py -> aidev.web.app；aidev/projects/__init__.py -> aidev.projects。"""
    relative = path.relative_to(root).with_suffix("")
    parts = list(relative.parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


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
    files = list((root / "aidev" / "web").glob("*.py"))
    service_file = root / "aidev" / "service.py"
    if service_file.is_file():
        files.append(service_file)
    service_pkg = root / "aidev" / "service"
    if service_pkg.is_dir():
        files.extend(service_pkg.glob("*.py"))
    projects_file = root / "aidev" / "projects.py"
    if projects_file.is_file():
        files.append(projects_file)
    projects_pkg = root / "aidev" / "projects"
    if projects_pkg.is_dir():
        files.extend(projects_pkg.glob("*.py"))
    client_file = root / "signet_client.py"
    if client_file.is_file():
        files.append(client_file)
    client_pkg = root / "signet_client"
    if client_pkg.is_dir():
        files.extend(client_pkg.glob("*.py"))
    return files


def in_scope(dot, scope):
    return dot == scope or dot.startswith(scope + ".")


def internal(dot):
    return bool(dot) and dot.split(".")[0] not in STDLIB_PREFIXES and (
        in_scope(dot, "aidev") or in_scope(dot, "signet_client"))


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
        failures.append("未发现任何边界探针目标模块（探针空转）")
        return report(False, failures, started)

    dots = {module_dots(path, root) for path in files}
    edges = set()
    for path in files:
        edges |= import_edges(path, module_dots(path, root))

    # 1. 反向依赖：service -> web 一律禁止（T20 保持）
    reverse = sorted({f"{src} -> {dst}" for src, dst in edges
                      if in_scope(src, "aidev.service") and in_scope(dst, "aidev.web")})
    if not bool(not reverse):
        failures.append(f"领域服务反向依赖 Web 层: {reverse[:5]}")

    # 4. 项目域边界：projects -> web/service 一律禁止（T21 新增）
    projects_reverse = sorted({f"{src} -> {dst}" for src, dst in edges
                               if in_scope(src, "aidev.projects")
                               and (in_scope(dst, "aidev.web") or in_scope(dst, "aidev.service"))})
    if not bool(not projects_reverse):
        failures.append(f"项目域反向依赖 Web/领域服务层: {projects_reverse[:5]}")

    # 5. 客户端薄壳边界：client -> aidev 禁止；aidev -> client 禁止（T21 新增）
    client_to_aidev = sorted({f"{src} -> {dst}" for src, dst in edges
                              if in_scope(src, "signet_client") and in_scope(dst, "aidev")})
    if not bool(not client_to_aidev):
        failures.append(f"客户端依赖服务端业务模块: {client_to_aidev[:5]}")
    aidev_files = list((root / "aidev").glob("**/*.py"))
    aidev_to_client = set()
    for path in aidev_files:
        dot = module_dots(path, root)
        for src, dst in import_edges(path, dot):
            if in_scope(dst, "signet_client"):
                aidev_to_client.add(f"{src} -> {dst}")
    if not bool(not aidev_to_client):
        failures.append(f"服务端依赖 CLI 客户端: {sorted(aidev_to_client)[:5]}")

    # 2. 子图无环（内部边才参与；T20 保持 + T21 扩展）
    internal_edges = {(s, d) for s, d in edges if internal(d)}
    for scope, label in (("aidev.web", "aidev.web"), ("aidev.service", "aidev.service"),
                         ("aidev.projects", "aidev.projects"), ("signet_client", "signet_client")):
        cycle = find_cycle({d for d in dots if in_scope(d, scope)}, internal_edges)
        if not bool(cycle is None):
            failures.append(f"{label} 子模块导入环: {' -> '.join(cycle)}")

    # 3. 领域函数不得由 web 层实现（T20 保持 + T21 扩展）
    sys.path.insert(0, str(root))
    misplaced = []
    pinned_names = list(SERVICE_PUBLIC_SIGNATURES) + list(PROJECTS_PUBLIC_SIGNATURES)
    try:
        import aidev.web  # noqa: F401
        for name in pinned_names:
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
        failures.append(f"Web 层实现了领域函数: {sorted(set(misplaced))[:5]}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
