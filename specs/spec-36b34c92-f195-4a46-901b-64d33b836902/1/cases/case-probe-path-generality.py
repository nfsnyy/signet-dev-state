# -*- coding: utf-8 -*-
"""case-probe-path-generality：路径占位符通用合成（REQ-1 / AC-01，规格目标红）。

目标形态：_check_endpoint 按 path 模板解析**全部**占位符并通用合成探测值——
signet 编排语义名（task_id/user/name）保留特殊供给，其余参数名一律合成
syntactically-valid 稳定探测 id（形态 ^[A-Za-z0-9][A-Za-z0-9._-]{5,63}$，
随机 hex 族内稳定）。红态根因：现行仅替换 {task_id}/{user}/{name} 三字面，
其余占位符原样发出 → 活体面 404 → 假 status_mismatch。

探针：
① 未知参数名模板经合成后正常命中（全绿；请求路径零花括号残留、动态段形态合法）；
② 同请求多槽位合成值互异（{itemId}/{tag_name} 不得同值）；
③ 同声明四凭据族合成值稳定（按族路径一致，防 200/404 交错假绿）；
④ 合成值不得撞上同前缀静态路由（静态 /api/v1/items/count/meta 恰被静态声明
   命中 4 次，模板声明探测不串门）；
⑤ 零占位符模板现行行为零回退。
"""
import re
import sys

from t40_probe import ALL_FAMILIES, FakeSut, endpoint, guard, interfaces_document, \
    load_engine, probe, settle

PROBE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{5,63}$")
AUTH401 = {"anonymous": [401], "user_token": [200], "sigt": [401],
           "session_cookie": [200]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    conformance = load_engine()

    # ---- ①②③：未知参数名全槽合成 ----
    tpl_multi = "/api/v1/items/{itemId}/tags/{tag_name}/meta"
    tpl_dash = "/api/v1/ledger/{ledger_id}"
    sut = FakeSut()
    sut.route("GET", tpl_multi, guard(("user_token", "session_cookie")))
    sut.route("GET", tpl_dash, guard(("user_token", "session_cookie")))
    interfaces = interfaces_document([
        endpoint("EP-01", "GET", tpl_multi, auth=AUTH401),
        endpoint("EP-02", "GET", tpl_dash, auth=AUTH401),
    ])
    findings, _notes = probe(conformance, interfaces, sut.app())
    if findings:
        brief = sorted({(f.get("code"), f.get("path")) for f in findings})
        failures.append(f"未知参数名模板应通用合成探测值后全绿，实际 {brief}"
                        "（红态根因：仅三字面替换，其余原样发出致 404 假 mismatch）")
    seen = sut.seen("GET")
    leaked = sorted({item["path"] for item in seen if "{" in item["path"]})
    if leaked:
        failures.append(f"探测路径残留占位符字面: {leaked}")

    multi_paths = sorted({item["path"] for item in seen if "/tags/" in item["path"]})
    dash_paths = sorted({item["path"] for item in seen
                         if item["path"].startswith("/api/v1/ledger/")})
    for label, paths, indexes in (("EP-01", multi_paths, (3, 5)),
                                  ("EP-02", dash_paths, (3,))):
        if len(paths) > 1:
            failures.append(f"{label} 四凭据族合成路径不一致: {paths}（同声明内须稳定）")
        if not paths:
            failures.append(f"{label} 假 SUT 未记录到探测请求（路径没到路由层）")
            continue
        segments = paths[0].strip("/").split("/")
        dynamic = tuple(segments[i] for i in indexes)
        for seg in dynamic:
            if not PROBE_ID.match(seg):
                failures.append(f"{label} 动态段 {seg!r} 非合法合成 id 形态")
        if len(set(dynamic)) != len(dynamic):
            failures.append(f"{label} 多槽位合成值同值: {paths[0]}")
    if multi_paths and dash_paths and multi_paths[0].split("/")[3] == dash_paths[0].split("/")[3]:
        failures.append("跨声明合成值首段撞车（items 段与 ledger 段同值，随机面异常）")

    # ---- ④：合成值不撞同前缀静态路由 ----
    sut2 = FakeSut()
    static_seen = {"count": 0}

    def static_handler(family, params, body):
        static_seen["count"] += 1
        return 200, {"ok": True}

    sut2.route("GET", "/api/v1/items/count/meta", static_handler)
    sut2.route("GET", "/api/v1/items/{id}/meta", guard(ALL_FAMILIES))
    interfaces2 = interfaces_document([
        endpoint("EP-10", "GET", "/api/v1/items/count/meta"),
        endpoint("EP-11", "GET", "/api/v1/items/{id}/meta"),
    ])
    findings2, _ = probe(conformance, interfaces2, sut2.app())
    if findings2:
        failures.append(f"静态+模板并存案应全绿，实际 {sorted({f.get('code') for f in findings2})}")
    if static_seen["count"] != 4:
        failures.append(f"静态路由 /api/v1/items/count/meta 应恰被 EP-10 探测命中 4 次，"
                        f"实际 {static_seen['count']} 次（模板合成值撞静态路由或替换缺漏）")
    ep11_paths = sorted({item["path"] for item in sut2.seen("GET")
                         if item["path"].startswith("/api/v1/items/")
                         and item["path"].endswith("/meta")
                         and item["path"] != "/api/v1/items/count/meta"})
    if len(ep11_paths) != 1:
        failures.append(f"EP-11 合成路径不稳定或非单值: {ep11_paths}")
    if ep11_paths and ep11_paths[0].split("/")[3] == "count":
        failures.append("模板合成值撞静态段 count（正向假绿风险）")

    # ---- ⑤：零占位符零回退 ----
    sut3 = FakeSut()
    sut3.route("GET", "/api/v1/ping", guard(ALL_FAMILIES))
    interfaces3 = interfaces_document([endpoint("EP-20", "GET", "/api/v1/ping")])
    findings3, _ = probe(conformance, interfaces3, sut3.app())
    if findings3:
        failures.append(f"无占位符模板现行行为被破坏: {findings3}")

    settle(failures)


if __name__ == "__main__":
    main()
