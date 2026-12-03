# -*- coding: utf-8 -*-
"""case-type-as-list：JSON Schema 可空写法 "type": [<类型>, "null"] 处置案（REQ-13①/机测锚②，F-07）。

现行行为（红态根因）：aidev/specs.py `_validate_schema_subset` 的
`schema_type not in SCHEMA_SUBSET_TYPES` 对 list 型 type 做 set 成员测试 →
TypeError: unhashable type: 'list' 逃逸为 internal.error（黑盒门序：c1→c3→actor→
c2(endpoints 处理)→TypeError→账本写入前，零账本污染）。

裁决项-1 两态断言（起草轮按建议裁决=「干净拒」落笔）：
  - 建议裁决（干净拒）：type-as-list → 干净拒 c2.interfaces_invalid，错误消息为
    人话（指明不支持联合类型/可空写法），绝不崩 TypeError；账本零写入。
  - 备选裁决（支持联合类型）：本用例断言翻转为「冻结成功」（owner 裁定后改断言，
    规范 §2.1 子集文本同步扩——失效面已列 task-draft）。
探针变体取自 novel-platform-foundation 契约的真实崩溃面（EP-03 三处
"type": ["object","null"]）+ items/required 位置的同族变体。
"""
import sys
import tempfile

from t38_freeze_probe import (full_endpoints_interfaces, make_repo, probe_freeze,
                              settle)

WANTED = "c2.interfaces_invalid"  # 裁决项-1=干净拒；若裁=支持，改为 None（应冻结成功）


def nullable_variant(mutate):
    value = full_endpoints_interfaces()
    mutate(value)
    return value


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t38-typelist-") as temporary:
        repo = make_repo(temporary)
        cases = [
            # novel 契约真实崩溃面：responses.success 嵌套 properties 内 type-as-list
            ("props-nullable",
             lambda v: v["endpoints"][1]["responses"]["success"]["properties"]["result"]
                       ["properties"].update({"current_design": {"type": ["object", "null"]}})),
            # 顶层 responses schema type-as-list
            ("top-nullable",
             lambda v: v["endpoints"][0]["responses"]["success"].update({"type": ["object", "null"]})),
            # items 位置 type-as-list
            ("items-nullable",
             lambda v: v["endpoints"][1]["responses"]["success"]["properties"]["result"]
                       ["properties"].update({"pending_issues": {"type": "array",
                                                                 "items": {"type": ["string", "null"]}}})),
            # 事件 payload type-as-list（同函数全函数覆盖）
            ("event-nullable",
             lambda v: v.update({"events": [{"id": "EVT-01", "event_type": "probe.event",
                                             "payload": {"type": ["object", "null"]}}]})),
        ]
        for index, (label, mutate) in enumerate(cases):
            outcome, detail = probe_freeze(temporary, repo, f"{index}-{label}",
                                           nullable_variant(mutate))
            if outcome == "crash":
                failures.append(f"{label}: F-07 未修复——非平台异常逃逸 {detail}（应干净拒 {WANTED}）")
            elif WANTED is None:
                if outcome != "frozen":
                    failures.append(f"{label}: 应冻结成功（联合类型裁决），实际 {outcome} {detail}")
            elif outcome != "rejected" or detail != WANTED:
                failures.append(f"{label}: 应拒 {WANTED}，实际 {outcome} {detail}")
    settle(failures)


if __name__ == "__main__":
    main()
