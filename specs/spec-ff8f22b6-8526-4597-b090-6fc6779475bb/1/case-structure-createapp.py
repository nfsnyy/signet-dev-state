"""case-structure-createapp：AC-01 create_app 只承担组合、中间件与路由注册
（must，目标形态案——起草期红为规格目标，模块化完成后转绿）。

结构探针：
  1. 全部业务路由处理器的 __qualname__ 不得含 "<locals>"——不得再定义于
     create_app 闭包内（业务端点必须生活在独立模块中）；
  2. 全部业务路由处理器的 __module__ 不得是 "aidev.web.app"（app.py 只留
     组合/中间件/注册）；
  3. 应用组合件在位：FastAPI 实例、/static 挂载、HTTP 中间件、三个异常处理器；
  4. 幂等组合：同一进程两次 create_app() 的路由表完全一致（组合无副作用漂移）。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import ROUTE_MANIFEST, load_aidev, report  # noqa: E402


def table(app):
    rows = []
    for route in app.routes:
        for method in sorted(getattr(route, "methods", None) or []):
            if method in ("HEAD", "OPTIONS"):
                continue
            rows.append((method, route.path, getattr(route, "endpoint", None)))
    return rows


def main():
    started = time.monotonic()
    failures = []
    load_aidev()
    from aidev.web.app import create_app

    app = create_app()
    rows = table(app)
    if not bool(len(rows) == len(ROUTE_MANIFEST)):
        failures.append(f"路由数漂移: {len(rows)} != {len(ROUTE_MANIFEST)}")

    nested = sorted({
        f"{method} {path} -> {getattr(ep, '__qualname__', ep)}"
        for method, path, ep in rows
        if ep is not None and "<locals>" in getattr(ep, "__qualname__", "")
    })
    if not bool(not nested):
        failures.append(f"{len(nested)} 个处理器仍定义于闭包内, 前 5: {nested[:5]}")

    in_app = sorted({
        f"{method} {path}"
        for method, path, ep in rows
        if ep is not None and getattr(ep, "__module__", None) == "aidev.web.app"
    })
    if not bool(not in_app):
        failures.append(f"{len(in_app)} 个处理器仍由 aidev.web.app 自身实现, 前 5: {in_app[:5]}")

    handler_modules = {
        getattr(ep, "__module__", None)
        for method, path, ep in rows
        if ep is not None and not getattr(ep, "__module__", "").startswith("fastapi")
    }
    handler_modules.discard(None)
    if not bool(len(handler_modules) >= 3):
        failures.append(
            f"Web 层须按职责拆分为多个模块，处理器实现模块仅 {len(handler_modules)} 个: {sorted(handler_modules)[:5]}")

    mounts = [getattr(route, "path", None) for route in app.routes
              if route.__class__.__name__ == "Mount"]
    if not bool("/static" in mounts and app.user_middleware and len(app.exception_handlers) >= 3):
        failures.append("应用组合件不完整（static/middleware/exception handlers）")

    second = table(create_app())
    if not bool(sorted((m, p) for m, p, _ in rows) == sorted((m, p) for m, p, _ in second)):
        failures.append("两次 create_app() 路由表不一致（组合存在副作用漂移）")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
