# -*- coding: utf-8 -*-
"""case-probe-body-by-declaration：探测体按契约声明合成（REQ-2 / AC-02，规格目标红）。

目标形态：interfaces 端点增可选 request.body 声明（schema 子集）→ 按声明合成
最小合法探测体；无声明的 POST/PUT/PATCH/DELETE 保持空体探测，且缺省期望容纳
4xx（活体面对空体返 400/404/422 不再判 mismatch——外部项目无需自证错误码）。
红态根因：现行 _probe_body 按四个钉死 signet 路径白名单合成，其余 POST 一律
空体，撞缺省声明 [200] 判 status_mismatch；request 键根本不被识别。

探针：
① 有声明 → 按声明合成最小合法体（观测体键=required 集、类型对位）→ 全绿；
② 无声明 POST 空体探得 400/404/422 → 缺省容纳零 findings；
③ GET 无声明 404 仍须报 mismatch（容纳逻辑不得吞读面漂移）；
④ 显式声明拒而活体放行 → auth_mismatch 仍报（容纳不掩盖允许/拒绝位反转）；
⑤ 嵌套 array/items 声明 → 合成 []（最小合法）；
⑥ signet 等价声明式：POST /api/users 携 request 声明 → 合成建号体全绿
   （白名单退役后的等价路径，不再依赖源码字面量）。
"""
import sys

from t40_probe import (ERROR_DECL, FakeSut, OK_DECL, endpoint, interfaces_document,
                       load_engine, probe, settle)


def strict_handler(required_types):
    """按声明形态校验请求体的 SUT 处理器：合法 → 200，否则 422。"""
    def handler(family, params, body):
        if family not in ("user_token", "session_cookie"):
            return 401, {"ok": False, "error": {"code": "auth.denied", "message": "m",
                                                "details": {}}}
        if isinstance(body, dict):
            for key, expected in required_types.items():
                value = body.get(key)
                if expected == "string" and not isinstance(value, str):
                    return 422, {"ok": False, "error": {"code": "body.invalid",
                                                        "message": key, "details": {}}}
                if expected == "integer" and not isinstance(value, int):
                    return 422, {"ok": False, "error": {"code": "body.invalid",
                                                        "message": key, "details": {}}}
                if expected == "array" and not isinstance(value, list):
                    return 422, {"ok": False, "error": {"code": "body.invalid",
                                                        "message": key, "details": {}}}
            return 200, {"ok": True}
        return 422, {"ok": False, "error": {"code": "body.required", "message": "m",
                                            "details": {}}}
    return handler


AUTH_WRITE = {"anonymous": [401], "user_token": [200], "sigt": [401],
              "session_cookie": [200]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    conformance = load_engine()

    # ---- ① 有声明 → 按声明合成最小合法体 ----
    sut = FakeSut()
    sut.route("POST", "/api/v1/orders", strict_handler({"name": "string", "qty": "integer"}))
    decl = endpoint("EP-01", "POST", "/api/v1/orders", auth=AUTH_WRITE,
                    request={"body": {"type": "object",
                                      "required": ["name", "qty"],
                                      "properties": {"name": {"type": "string"},
                                                     "qty": {"type": "integer"}}}})
    findings, _ = probe(conformance, interfaces_document([decl]), sut.app())
    if findings:
        failures.append(f"按声明合成探测体应全绿，实际 "
                        f"{sorted({(f.get('code'), f.get('actual')) for f in findings})}"
                        "（红态根因：/api/v1/orders 不在钉死白名单，现行发空体被拒 422）")
    bodies = [item["body"] for item in sut.seen("POST")
              if item["family"] in ("user_token", "session_cookie")]
    for body in bodies:
        if not isinstance(body, dict):
            failures.append(f"有声明 POST 应发 JSON 对象探测体，实际 {body!r}")
            continue
        if set(body) != {"name", "qty"}:
            failures.append(f"探测体键应恰为声明 required 集 {{name,qty}}，实际 {sorted(body)}")

    # ---- ② 无声明空体：缺省容纳 4xx ----
    for status in (400, 404, 422):
        sut_n = FakeSut()

        def rejecter(family, params, body, s=status):
            if family in ("user_token", "session_cookie"):
                return s, {"ok": False, "error": {"code": f"reject.{s}", "message": "m",
                                                  "details": {}}}
            return 401, {"ok": False, "error": {"code": "auth.denied", "message": "m",
                                                "details": {}}}

        sut_n.route("POST", "/api/v1/widgets", rejecter)
        findings_n, notes_n = probe(conformance, interfaces_document(
            [endpoint("EP-N", "POST", "/api/v1/widgets", auth=AUTH_WRITE)]), sut_n.app())
        if findings_n:
            failures.append(f"无声明 POST 空体探得 {status} 应容纳（零 findings），实际 "
                            f"{sorted({f.get('code') for f in findings_n})}"
                            "（红态根因：缺省期望不含 4xx，外部项目正确拒空体被误判）")
        tolerated = [n for n in notes_n
                     if n.get("code") == "probe.status_tolerated"
                     and n.get("actual") == status and n.get("declaration_id") == "EP-N"]
        if not tolerated:
            failures.append(f"4xx 容纳须留痕 probe.status_tolerated（actual={status}，含 "
                            f"declaration_id/family），实际 notes={[n.get('code') for n in notes_n]}"
                            "（容纳无痕=无法审计吞掉了什么）")

    # ---- ③ GET 无声明 404 仍严格 ----
    sut_g = FakeSut()
    sut_g.route("GET", "/api/v1/ghost", lambda family, params, body: (404, {
        "ok": False, "error": {"code": "nope", "message": "m", "details": {}}}))
    findings_g, _ = probe(conformance, interfaces_document(
        [endpoint("EP-G", "GET", "/api/v1/ghost", auth=AUTH_WRITE)]), sut_g.app())
    if not any(f.get("code") == "c8.conformance_status_mismatch" for f in findings_g):
        failures.append(f"GET 无声明端点探得 404 仍须报 status_mismatch（4xx 容纳仅限无声明"
                        f"写方法空体），实际 {sorted({f.get('code') for f in findings_g})}")

    # ---- ④ 声明拒而活体放行仍报反转 ----
    sut_x = FakeSut()
    sut_x.route("POST", "/api/v1/escape", lambda family, params, body: (200, {"ok": True}))
    decl_x = endpoint("EP-04", "POST", "/api/v1/escape",
                      auth={"anonymous": [401], "user_token": [401],
                            "sigt": [401], "session_cookie": [401]})
    findings_x, _ = probe(conformance, interfaces_document([decl_x]), sut_x.app())
    if not any(f.get("code") == "c8.conformance_auth_mismatch" for f in findings_x):
        failures.append(f"声明只拒而活体放行必须报 auth_mismatch（容纳逻辑不得掩盖反转），"
                        f"实际 {findings_x}")

    # ---- ⑤ 嵌套 array 声明 → 合成 [] ----
    sut_nest = FakeSut()
    sut_nest.route("POST", "/api/v1/batch", strict_handler({"tags": "array"}))
    decl_nest = endpoint("EP-05", "POST", "/api/v1/batch", auth=AUTH_WRITE,
                         request={"body": {"type": "object", "required": ["tags"],
                                           "properties": {"tags": {"type": "array",
                                                                    "items": {"type": "string"}}}}})
    findings_nest, _ = probe(conformance, interfaces_document([decl_nest]), sut_nest.app())
    if findings_nest:
        failures.append(f"嵌套 array 声明应合成最小合法体（tags=[]）全绿，实际 "
                        f"{sorted({f.get('actual') for f in findings_nest})}")
    for item in sut_nest.seen("POST"):
        if item["family"] in ("user_token", "session_cookie"):
            body = item["body"] or {}
            if not isinstance(body.get("tags"), list):
                failures.append(f"tags 应合成为 array，实际体 {body!r}")

    # ---- ⑥ signet 等价声明式（白名单退役后的 /api/users 形态） ----
    sut_u = FakeSut()
    created = []

    def create_handler(family, params, body):
        if family == "anonymous":
            return 401, {"ok": False, "error": {"code": "auth.required", "message": "m",
                                                "details": {}}}
        if family not in ("user_token", "session_cookie"):
            return 403, {"ok": False, "error": {"code": "authz.operator_only",
                                                "message": "m", "details": {}}}
        created.append(body)
        if isinstance(body, dict) and isinstance(body.get("user"), str) \
                and isinstance(body.get("password"), str):
            return 200, {"ok": True}
        return 400, {"ok": False, "error": {"code": "user.invalid", "message": "m",
                                            "details": {}}}

    sut_u.route("POST", "/api/users", create_handler)
    decl_u = endpoint("EP-06", "POST", "/api/users",
                      auth={"anonymous": [401], "user_token": [200],
                            "sigt": [403], "session_cookie": [200]},
                      request={"body": {"type": "object", "required": ["user", "password"],
                                        "properties": {"user": {"type": "string"},
                                                       "password": {"type": "string"}}}})
    findings_u, _ = probe(conformance, interfaces_document([decl_u]), sut_u.app())
    if findings_u:
        failures.append(f"声明式建号体合成应全绿，实际 "
                        f"{sorted({f.get('code') for f in findings_u})}")
    if created and not all(isinstance(b, dict) and b.get("user") and b.get("password")
                           for b in created):
        failures.append(f"EP-06 正向族探测体缺 user/password: {created}")

    settle(failures)


if __name__ == "__main__":
    main()
