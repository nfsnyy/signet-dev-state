"""case-structure-routes：AC-03/AC-05 路由唯一注册与全集钉名（must，现行即绿）。

结构探针：
  1. create_app() 路由表 (method, path) 集合与钉名清单 ROUTE_MANIFEST（基线实机
     提取，恰 73 对，含 FastAPI 默认文档路由）完全一致——重构不得增删改任何路由；
  2. 每对 (method, path) 只注册一次（无重复注册）；
  3. 应用组合件在位：/static 静态挂载、HTTP 中间件、三个异常处理器。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import ROUTE_MANIFEST, load_aidev, report  # noqa: E402


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.web.app import create_app

    app = create_app()

    # 1. 路由全集与钉名清单一致
    seen = []
    for route in app.routes:
        methods = sorted(getattr(route, "methods", None) or [])
        for method in methods:
            if method in ("HEAD", "OPTIONS"):
                continue
            seen.append((method, route.path))
    actual = set(seen)
    expected = set(ROUTE_MANIFEST)
    if not bool(len(seen) == len(actual)):
        duplicates = sorted({item for item in seen if seen.count(item) > 1})
        failures.append(f"路由重复注册: {duplicates[:5]}")
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if not bool(not missing and not extra):
        failures.append(f"路由全集漂移: missing={missing[:5]} extra={extra[:5]}")

    # 2. 应用组合件在位
    mounts = [getattr(route, "path", None) for route in app.routes
              if route.__class__.__name__ == "Mount"]
    if not bool("/static" in mounts):
        failures.append(f"静态挂载缺失: mounts={mounts}")
    if not bool(len(app.user_middleware) >= 1):
        failures.append("HTTP 中间件缺失")
    if not bool(len(app.exception_handlers) >= 3):
        failures.append(f"异常处理器不足 3 个: {len(app.exception_handlers)}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
