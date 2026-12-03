# -*- coding: utf-8 -*-
"""case-interfaces-keys：interfaces 三键在场性校验案（REQ-13②/机测锚③，F-08）。

现行行为（红态根因）：validate_interfaces 对 endpoints/forms/events 全部
「缺键即跳过」（`interfaces.get(...)` 为 None 不 engage）——{"version": 1} 通过
c2 并成功冻结（novel 部署探针事故实证：spec-4962e351 v1 即此产物，非签署内容）。
§2.1 范式：interfaces = {version: 1, endpoints[], forms[], events[]} 三键必备。

断言口径（裁决项-2 建议=c2.interfaces_invalid：形状错误非缺席；若裁=
c2.interfaces_missing 则翻转 WANTED）：
  - 缺任一键 / 键为 null → 拒冻（携带即按范式校验，与 interface_class 无关）；
  - 三键齐全且为空列表 → 合法（冻结成功，修复不得误伤）；
  - interface_class=true 且 interfaces 整体缺失/null → 仍 c2.interfaces_missing
    （既有在场性门零回退）。
"""
import sys
import tempfile

from t38_freeze_probe import full_endpoints_interfaces, make_repo, probe_freeze, settle

WANTED = "c2.interfaces_invalid"  # 裁决项-2=形状错误归 invalid；若裁=missing 则翻转


def variant(mutate):
    value = full_endpoints_interfaces()
    mutate(value)
    return value


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t38-keys-") as temporary:
        repo = make_repo(temporary)

        def expect(label, interfaces, wanted, interface_class=False):
            outcome, detail = probe_freeze(temporary, repo, label, interfaces,
                                           interface_class=interface_class)
            if wanted is None:
                if outcome != "frozen":
                    failures.append(f"{label}: 应冻结成功，实际 {outcome} {detail}")
            elif outcome == "crash":
                failures.append(f"{label}: 非平台异常逃逸 {detail}（应拒 {wanted}）")
            elif outcome != "rejected" or detail != wanted:
                failures.append(f"{label}: 应拒 {wanted}，实际 {outcome} {detail}")

        # F-08 本体贴：探针事故同款 {"version": 1}
        expect("version-only", {"version": 1}, WANTED)
        expect("version-only-iface-class", {"version": 1}, WANTED, interface_class=True)
        # 逐键缺席
        for key in ("endpoints", "forms", "events"):
            expect(f"missing-{key}",
                   variant(lambda v, k=key: v.pop(k)), WANTED)
        # 键为 null
        for key in ("endpoints", "forms", "events"):
            expect(f"null-{key}",
                   variant(lambda v, k=key: v.update({k: None})), WANTED)
        # 三键齐全空列表：合法形态不得误伤
        expect("empty-lists", {"version": 1, "endpoints": [], "forms": [], "events": []}, None)
        # 既有在场性门零回退：interface_class=true 且 interfaces 整体缺失 → missing
        expect("iface-class-absent", None, "c2.interfaces_missing", interface_class=True)
    settle(failures)


if __name__ == "__main__":
    main()
