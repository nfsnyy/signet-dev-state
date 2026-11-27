"""AC-01：75 案分层归类落地——layer 类属性逐类显式、逐文件钉扎清单一致、
口径方向正确（quick 不触服务 / integration 触服务）、冻结件钉名模块路径可解析。

规格目标红：基线无 layer 属性（红理由=缺失能力本身）。
"""

import importlib
import inspect
import json
import sys
import time
import unittest

from case_t26_common import (
    INTEGRATION_COUNT,
    INTEGRATION_FILES,
    PINNED_MODULE_PATHS,
    QUICK_COUNT,
    QUICK_FILES,
    SERVICE_SIGNALS,
    TOTAL_COUNT,
    fixture_fail,
    report,
    tests_dir,
)


def collect_test_classes(module):
    classes = []
    for _name, member in inspect.getmembers(module, inspect.isclass):
        if issubclass(member, unittest.TestCase) and member is not unittest.TestCase:
            if member.__module__ == module.__name__:
                classes.append(member)
    return classes


def main():
    started = time.monotonic()
    failures = []
    try:
        sys.path.insert(0, str(tests_dir().parent))
        test_files = sorted(
            path.name for path in tests_dir().glob("test_*.py"))
    except Exception as error:  # pragma: no cover - 环境级失败
        return fixture_fail(started, f"tests/ 勘察前置失败: {error!r}")

    if not test_files:
        return fixture_fail(started, "tests/ 下无 test_*.py（平台仓路径错？）")

    expected = dict(QUICK_FILES)
    expected.update(INTEGRATION_FILES)
    expected_layer = {name: "quick" for name in QUICK_FILES}
    expected_layer.update({name: "integration" for name in INTEGRATION_FILES})
    unexpected = [name for name in test_files if name not in expected]
    missing = [name for name in expected if name not in test_files]
    for name in unexpected:
        failures.append(f"未钉扎的新测试文件（归类缺位）: {name}")
    for name in missing:
        failures.append(f"钉扎清单中的测试文件缺失: {name}")

    layer_counts = {"quick": 0, "integration": 0}
    for name in test_files:
        if name not in expected:
            continue
        module_name = "tests." + name[:-3]
        try:
            module = importlib.import_module(module_name)
        except Exception as error:
            failures.append(f"{name}: 模块导入失败 {error!r}")
            continue
        classes = collect_test_classes(module)
        if not classes:
            failures.append(f"{name}: 无 TestCase 类")
            continue
        loader = unittest.TestLoader()
        for cls in classes:
            layer = getattr(cls, "layer", None)
            if layer not in ("quick", "integration"):
                failures.append(
                    f"{name}:{cls.__name__}: 缺显式 layer 类属性（quick/integration）")
                continue
            if layer != expected_layer[name]:
                failures.append(
                    f"{name}:{cls.__name__}: layer={layer} 与钉扎清单 {expected_layer[name]} 不符")
                continue
            case_names = loader.getTestCaseNames(cls)
            layer_counts[layer] += len(case_names)
            source = inspect.getsource(cls)
            hits = [signal for signal in SERVICE_SIGNALS if signal in source]
            if layer == "quick" and hits:
                failures.append(
                    f"{name}:{cls.__name__}: 快速层出现服务信号 {hits}（归类口径违例）")
            if layer == "integration" and not hits:
                failures.append(
                    f"{name}:{cls.__name__}: 集成层无任何服务信号（归类口径存疑）")

    if layer_counts["quick"] != QUICK_COUNT:
        failures.append(
            f"快速层用例数 {layer_counts['quick']} != 钉扎 {QUICK_COUNT}")
    if layer_counts["integration"] != INTEGRATION_COUNT:
        failures.append(
            f"集成层用例数 {layer_counts['integration']} != 钉扎 {INTEGRATION_COUNT}")
    if sum(layer_counts.values()) != TOTAL_COUNT:
        failures.append(
            f"分层合计 {sum(layer_counts.values())} != 既有全量 {TOTAL_COUNT}")

    for dotted in PINNED_MODULE_PATHS:
        try:
            importlib.import_module(dotted)
        except Exception as error:
            failures.append(f"冻结件钉名模块路径不可解析: {dotted} ({error!r})")

    return report(not failures, failures, started, extra={
        "quick_count": layer_counts["quick"],
        "integration_count": layer_counts["integration"],
        "files_seen": len(test_files),
    })


if __name__ == "__main__":
    sys.exit(main())
