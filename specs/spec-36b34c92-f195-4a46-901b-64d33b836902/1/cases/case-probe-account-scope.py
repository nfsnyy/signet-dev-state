# -*- coding: utf-8 -*-
"""case-probe-account-scope：探测资源作用域与显式降级（REQ-3 / AC-03，规格目标红）。

目标形态：_probe_account 直写 signet 服务端 users.json 的行为收归**被测面声明的
探测资源供给钩子**（surface.probe_supplies，module:attr，形态同 credentials；
引擎面 check_contract(probe_supplies=...)）。无供给钩子时 signet 编排语义占位
（{user}/{name}）不可得 → **正向 2xx 族探测显式降级**（skips 留痕，不出
finding、不造假凭据、零被测面写入）；声明为非 2xx 的族（授权层先拒）照常探测。
signet in-proc 面现行行为零回归（供给在场=等价现行，另案钉）。

探针：
① 无供给 + {user} 模板：正向族（user_token/session_cookie）零请求发出且留痕
   probe.resource_unavailable（**每声明一条聚合留痕**：declaration_id + families
   列表，非 per-family 单族条目）；声明 401 的族照常
   探测全合；隔离 HOME 下 .signet/users.json 不得出现（零污染，修复前现行即写
   =红态实害）；请求路径零 "{user}" 字面残留；
② 无供给 + {name} 模板：同①降级留痕（修复前发 hints.md 字面 + 空体 POST 撞
   [200] 判红）；
③ 有供给钩子：钩子返回 params 用于替换（provided-user-1/provided-doc.md 命中
   SUT），四族按矩阵探测全绿、零降级留痕、零本机凭据存储写入；
④ 供给钩子抛错：折算 probe.supplies_failed 留痕而非未捕获异常（探测面故障
   不得炸整个 conformance 阶段）；
⑤ 复测幂等：无供给路径重复探测 users.json 字节恒等（零写入）。
红态根因：现行 check_contract 无 skips/probe_supplies 参数面；_probe_account
直写 users.json；无降级通道（正向族照发合成账号名 → 外部面 404 假 mismatch）。
"""
import sys
import tempfile
from pathlib import Path

from t40_probe import (FakeSut, endpoint, guard, interfaces_document, isolate_home,
                       load_engine, probe, reset_probe_store, settle)

TPL_USER = "/api/v1/thing/{user}/meta"
TPL_NAME = "/api/v1/docs/{name}"
AUTH = {"anonymous": [401], "user_token": [200], "sigt": [401],
        "session_cookie": [200]}
POSITIVE = ("user_token", "session_cookie")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    conformance = load_engine()

    with tempfile.TemporaryDirectory(prefix="aidev-t40-scope-") as temporary:
        tmp = Path(temporary)
        isolate_home(tmp)
        store = reset_probe_store(tmp)
        interfaces = interfaces_document([
            endpoint("EP-01", "GET", TPL_USER, auth=AUTH),
            endpoint("EP-02", "GET", TPL_NAME, auth=AUTH),
        ])

        # ---- ①② 无供给 → 正向族降级留痕、零 findings、零存储污染 ----
        sut = FakeSut()
        sut.route("GET", TPL_USER, guard(POSITIVE))
        sut.route("GET", TPL_NAME, guard(POSITIVE))
        findings, notes = probe(conformance, interfaces, sut.app())
        if any(note.get("code") == "probe.channel_absent" for note in notes):
            failures.append("check_contract 无 skips/probe_supplies 目标参数面"
                            f"（红态根因=现行无降级通道）: {notes}")
        if findings:
            failures.append(f"资源不可得应显式降级而非误报 mismatch，实际 "
                            f"{sorted({(f.get('code'), f.get('declaration_id')) for f in findings})}"
                            "（红态根因：现行直造 signet 账号名/文档名发往外部面 → 404 假红）")
        codes = sorted({note.get("code") for note in notes})
        if "probe.resource_unavailable" not in codes:
            failures.append(f"降级须留痕 probe.resource_unavailable（含 declaration_id 与正向族清单），"
                            f"实际 notes={codes or notes}")
        else:
            # 留痕形态钉扎（引擎事实源 aidev.conformance._check_endpoint）：**每声明
            # 一条聚合留痕**——键 families 列该声明被跳过的正向族清单；不采 per-family
            # 单族条目（那是 findings 的 credential_family 口径，降级留痕与之区分）。
            unavailable = [note for note in notes
                           if note.get("code") == "probe.resource_unavailable"]
            per_family = [note for note in unavailable if "credential_family" in note]
            if per_family:
                failures.append(f"降级留痕应为每声明一条聚合条目（键 families），实际出现 "
                                f"per-family 单族条目 {per_family}")
            by_decl = {}
            for note in unavailable:
                decl_id = note.get("declaration_id")
                if not decl_id:
                    failures.append(f"留痕应指向声明条目，实际 {note}")
                    continue
                by_decl.setdefault(decl_id, []).append(note)
            duplicated = {decl_id: len(items)
                          for decl_id, items in by_decl.items() if len(items) > 1}
            if duplicated:
                failures.append(f"同一声明的降级留痕必须唯一（零 per-family 重复条目），实际 "
                                f"{duplicated}")
            for decl_id, items in by_decl.items():
                families = set(items[0].get("families") or [])
                if families != set(POSITIVE):
                    failures.append(f"留痕 families 应恰为被跳过的正向族 "
                                    f"{sorted(POSITIVE)}，实际 {sorted(families)}（{decl_id}）")
            missing_decl = {"EP-01", "EP-02"} - set(by_decl)
            if missing_decl:
                failures.append(f"每条无供给的正向族声明各留痕一条，缺 "
                                f"{sorted(missing_decl)} 的 probe.resource_unavailable 条目")
        positive_requests = [item for item in sut.seen("GET") if item["family"] in POSITIVE]
        if positive_requests:
            failures.append(f"无供给时正向族不得发探测（造假凭据违例），实际 "
                            f"{[(r['path'], r['family']) for r in positive_requests][:4]}")
        leaked = sorted({item["path"] for item in sut.seen("GET") if "{" in item["path"]})
        if leaked:
            failures.append(f"降级不得把占位符原样发出: {leaked}")
        if store.exists():
            failures.append(f"非 signet 面探测污染凭据存储: {store}（REQ-3 直写 users.json 实害）")

        # ---- ③ 有供给 → 等价现行正常探测 ----
        supplies_dir = tmp / "supplies"
        supplies_dir.mkdir()
        (supplies_dir / "probe_supplies.py").write_text(
            "def supplies(task_id, repository):\n"
            "    return {'params': {'user': 'provided-user-1', 'name': 'provided-doc.md'},\n"
            "            'bodies': {}}\n",
            encoding="utf-8", newline="\n")
        sys.path.insert(0, str(supplies_dir))
        try:
            import probe_supplies as supplies_module
            sut3 = FakeSut()
            sut3.route("GET", TPL_USER, guard(POSITIVE))
            sut3.route("GET", TPL_NAME, guard(POSITIVE))
            findings3, notes3 = probe(conformance, interfaces, sut3.app(),
                                      probe_supplies=supplies_module.supplies)
            if any(n.get("code") == "probe.channel_absent" for n in notes3):
                failures.append("check_contract 不接受 probe_supplies 参数（供给通道缺席）: "
                                f"{notes3}")
            if findings3:
                failures.append(f"供给在场时应全绿，实际 "
                                f"{sorted({(f.get('code'), f.get('path')) for f in findings3})}")
            hit = sorted({item["path"] for item in sut3.seen("GET")})
            if hit and hit != ["/api/v1/docs/provided-doc.md",
                               "/api/v1/thing/provided-user-1/meta"]:
                failures.append(f"供给值未用于路径替换: {hit}")
            if not hit:
                failures.append("供给在场时四族探测应发出（SUT 零记录=探测被整体跳过）")
            if store.exists():
                failures.append(f"外部供给路径仍写 signet 凭据存储: {store}")
        finally:
            sys.path.remove(str(supplies_dir))

        # ---- ④ 供给钩子抛错 → supplies_failed 留痕，不炸对账 ----
        (supplies_dir / "boom_supplies.py").write_text(
            "def supplies(task_id, repository):\n"
            "    raise RuntimeError('boom')\n",
            encoding="utf-8", newline="\n")
        sys.path.insert(0, str(supplies_dir))
        try:
            import boom_supplies
            sut4 = FakeSut()
            sut4.route("GET", TPL_USER, guard(POSITIVE))
            try:
                findings4, notes4 = probe(conformance, interfaces_document(
                    [endpoint("EP-01", "GET", TPL_USER, auth=AUTH)]),
                    sut4.app(), probe_supplies=boom_supplies.supplies)
            except Exception as error:  # noqa: BLE001
                failures.append(f"供给钩子异常未折算降级（炸对账面）: "
                                f"{type(error).__name__}: {error}")
            else:
                if findings4:
                    failures.append(f"供给异常面应降级零 findings，实际 {findings4}")
                if not any(note.get("code") == "probe.supplies_failed" for note in notes4):
                    failures.append(f"供给异常须留痕 probe.supplies_failed，实际 notes="
                                    f"{[n.get('code') for n in notes4]}")
        finally:
            sys.path.remove(str(supplies_dir))

        # ---- ⑤ 复测幂等：无供给路径零写入 ----
        before = store.read_bytes() if store.exists() else None
        sut5 = FakeSut()
        sut5.route("GET", TPL_USER, guard(POSITIVE))
        probe(conformance, interfaces_document([endpoint("EP-01", "GET", TPL_USER,
                                                          auth=AUTH)]), sut5.app())
        after = store.read_bytes() if store.exists() else None
        if before != after:
            failures.append(f"复测改动了凭据存储（before={before!r} after={after!r}）")

    settle(failures)


if __name__ == "__main__":
    main()
