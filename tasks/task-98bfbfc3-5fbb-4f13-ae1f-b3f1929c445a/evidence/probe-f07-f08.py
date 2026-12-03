# -*- coding: utf-8 -*-
# T38 起草轮最小复现探针：直调 aidev.specs.validate_interfaces
# 证实/证伪两个高置信锚：
#   F-07  specs.py:299  schema_type not in SCHEMA_SUBSET_TYPES（type 为 list 时 TypeError: unhashable type 'list'）
#   F-08  {"version": 1}（缺 endpoints/forms/events）通过 c2 校验并成功冻结
# 用法：python probe-f07-f08.py <SIGNET_PLATFORM_REPO>
import json
import os
import sys

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SIGNET_PLATFORM_REPO", "."))

from aidev.errors import PlatformError
from aidev import specs

AUTH = {family: 200 for family in ("anonymous", "user_token", "sigt", "session_cookie")}

results = []

# --- F-07 探针 A：type 为 list（JSON Schema 可空写法）的最小契约 ---
f07_interfaces = {
    "version": 1,
    "endpoints": [
        {
            "id": "EP-01",
            "method": "GET",
            "path": "/api/probe",
            "auth": dict(AUTH),
            "responses": {
                "success": {
                    "type": "object",
                    "properties": {
                        "result": {"type": ["object", "null"]},  # 可空写法，type 为 list
                    },
                },
                "rejection": {"type": "object"},
            },
        }
    ],
    "forms": [],
    "events": [],
}
try:
    specs.validate_interfaces(f07_interfaces)
    results.append({"probe": "f07-type-as-list", "outcome": "pass",
                    "detail": "validate_interfaces 接受 type-as-list（无异常）"})
except PlatformError as exc:
    results.append({"probe": "f07-type-as-list", "outcome": "clean_reject",
                    "detail": f"PlatformError {exc.code}: {exc.message}"})
except TypeError as exc:
    results.append({"probe": "f07-type-as-list", "outcome": "typeerror_crash",
                    "detail": f"TypeError: {exc}（F-07 锚证实：set 成员测试遇 list）"})

# --- F-07 同族排查：其余「不可哈希对象进 set/dict 成员测试」隐患 ---
# unknown = set(schema) - SCHEMA_SUBSET_KEYWORDS：schema 键必为 str（JSON），安全
# endpoint_id in endpoint_ids / method_path in method_paths：均为 str/tuple(str)，安全
# required 元素进 `item not in properties`（dict 成员测试）：required 已先校验为 str 列表，安全
# 结论留档：同族隐患仅 specs.py:299 一处（type 值未做 isinstance(str) 前置校验）

# --- F-08 探针 B：interfaces = {"version": 1}（缺 endpoints/forms/events）---
f08_interfaces = {"version": 1}
try:
    specs.validate_interfaces(f08_interfaces)
    results.append({"probe": "f08-missing-keys", "outcome": "pass",
                    "detail": "validate_interfaces 接受缺三键的 interfaces（F-08 证实：门链宽松）"})
except PlatformError as exc:
    results.append({"probe": "f08-missing-keys", "outcome": "clean_reject",
                    "detail": f"PlatformError {exc.code}: {exc.message}"})
except TypeError as exc:
    results.append({"probe": "f08-missing-keys", "outcome": "typeerror_crash",
                    "detail": f"TypeError: {exc}"})

# --- 对照探针 C：合法完整三键声明仍应通过（证明探针本身不是全红）---
ok_interfaces = {
    "version": 1,
    "endpoints": [
        {
            "id": "EP-01",
            "method": "GET",
            "path": "/api/probe",
            "auth": dict(AUTH),
            "responses": {
                "success": {"type": "object", "properties": {"result": {"type": "object"}}},
                "rejection": {"type": "object"},
            },
        }
    ],
    "forms": [],
    "events": [],
}
try:
    specs.validate_interfaces(ok_interfaces)
    results.append({"probe": "control-valid-full", "outcome": "pass",
                    "detail": "合法完整声明通过（对照绿）"})
except Exception as exc:  # noqa: BLE001
    results.append({"probe": "control-valid-full", "outcome": "unexpected_fail",
                    "detail": f"{type(exc).__name__}: {exc}"})

for item in results:
    print(json.dumps(item, ensure_ascii=False))

# 结算：F-07 证实条件=f07 探针 typeerror_crash；F-08 证实条件=f08 探针 pass
verdict = {
    "ok": results[0]["outcome"] == "typeerror_crash"
          and results[1]["outcome"] == "pass"
          and results[2]["outcome"] == "pass",
    "stage": "assert",
    "f07_confirmed": results[0]["outcome"] == "typeerror_crash",
    "f08_confirmed": results[1]["outcome"] == "pass",
    "control_pass": results[2]["outcome"] == "pass",
}
print(json.dumps(verdict, ensure_ascii=False))
