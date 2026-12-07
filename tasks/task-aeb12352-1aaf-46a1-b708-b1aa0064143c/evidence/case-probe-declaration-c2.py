# -*- coding: utf-8 -*-
"""case-probe-declaration-c2：request/probe_supplies 声明面 c2 schema + 规范双载体同步（REQ-2/REQ-5，规格目标红）。

目标形态：
- c2 validate_interfaces 认端点可选键 request（{"body": <schema 子集>}）：
  body 必须 type=object 且过既有 _validate_schema_subset 面；仅写方法
  （POST/PUT/PATCH/DELETE）可携；非法形态一律 c2.interfaces_invalid 且消息
  指向 endpoint <id>.request 路径。
- c2 认 surface 可选键 probe_supplies（module:attr 形态，kind=asgi/http 皆可）；
  未知键拒止延续 T39 语义。
- doc/三件套编写规范.md §2.1 同步声明范式（双载体一致，F-08 教训一次到位），
  且 T39 既有锚全部保留（文档修订不得擦除 surface 范式与 #38① 成文锚）。

探针：
① 良构 request 声明通过（required+properties / array items / 各写方法）；
② 非法 request 六形态逐条拒 + 消息锚（非 object / 未知键 / body 非 object 型 /
   body 缺 type / schema 关键字越界 / GET 携 request）；
③ probe_supplies 良构通过 + 非 module:attr 拒 + http kind 亦容；
④ §2.1 新范式锚在场（request.body / probe_supplies / 占位符通用合成 /
   缺省期望容纳）；
⑤ T39 既有锚零擦除（surface/"kind"/asgi/base_url/--conformance-surface/
   {user}/{name}/事后清理 全保留）。
红态根因：现行 c2 不认 request 键（未知键静默通过=无校验）；probe_supplies 同；
规范 §2.1 无新范式锚。
"""
import sys
from pathlib import Path

from t40_probe import PLATFORM, ERROR_DECL, OK_DECL, interfaces_document, settle


def validate(interfaces):
    from aidev.errors import PlatformError
    from aidev.specs import validate_interfaces
    try:
        validate_interfaces(interfaces)
        return None
    except PlatformError as error:
        return error


def ep(decl_id, method, path, request=None, extra=None):
    item = {"id": decl_id, "method": method, "path": path,
            "auth": {"anonymous": [401], "user_token": [200], "sigt": [403],
                     "session_cookie": [200]},
            "responses": {"success": OK_DECL, "rejection": ERROR_DECL}}
    if request is not None:
        item["request"] = request
    if extra:
        item.update(extra)
    return item


GOOD_BODIES = [
    ("required+properties", {"body": {"type": "object", "required": ["name"],
                                      "properties": {"name": {"type": "string"}}}}),
    ("array items", {"body": {"type": "object", "required": ["tags"],
                              "properties": {"tags": {"type": "array",
                                                      "items": {"type": "string"}}}}}),
    ("空 properties", {"body": {"type": "object"}}),
]

BAD_REQUESTS = [
    ("request 非 object", "not-a-dict", "request"),
    ("request 未知键", {"body": {"type": "object"}, "schema": {}}, "schema"),
    ("body 缺 type", {"body": {"properties": {}}}, "body"),
    ("body type 非 object", {"body": {"type": "string"}}, "body"),
    ("body 越界关键字", {"body": {"type": "object", "minimum": 1}}, "body"),
    ("GET 携 request", {"body": {"type": "object"}}, "GET"),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []

    # ---- ① 良构 request 通过 ----
    for label, request in GOOD_BODIES:
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            error = validate(interfaces_document([ep("EP-R", method, "/api/v1/x", request=request)]))
            if error is not None:
                failures.append(f"良构 request（{label}/{method}）应通过 c2，实际 "
                                f"{error.code}: {str(getattr(error, 'message', error))[:150]}"
                                "（红态根因：现行端点声明无 request 键概念）")

    # ---- ② 非法 request 逐条拒 + 消息锚 ----
    for label, request, anchor in BAD_REQUESTS:
        method = "GET" if anchor == "GET" else "POST"
        error = validate(interfaces_document([ep("EP-R", method, "/api/v1/x",
                                                 request=(request if anchor != "GET" else request))]))
        if error is None:
            failures.append(f"非法 request（{label}）应拒 c2.interfaces_invalid，实际通过")
            continue
        if error.code != "c2.interfaces_invalid":
            failures.append(f"非法 request（{label}）错误码应=c2.interfaces_invalid，实际 {error.code}")
            continue
        message = str(getattr(error, "message", error))
        if "request" not in message or anchor not in message:
            failures.append(f"非法 request（{label}）错误消息应含锚 {anchor!r}（指向 endpoint.request 面），实际 {message[:150]}")

    # ---- ③ probe_supplies ----
    for surface in ({"kind": "asgi", "app": "m:f", "probe_supplies": "m:supplies"},
                    {"kind": "http", "base_url": "http://127.0.0.1:8123",
                     "probe_supplies": "m:supplies"}):
        error = validate(interfaces_document([], surface=surface))
        if error is not None:
            failures.append(f"良构 probe_supplies（kind={surface['kind']}）应通过，实际 "
                            f"{error.code}: {str(getattr(error, 'message', error))[:150]}"
                            "（红态根因：现行 surface 未知键拒止=无该声明位）")
    for label, value in (("非 module:attr", "no_colon"), ("空串", ""), ("非字符串", 7)):
        error = validate(interfaces_document([], surface={"kind": "asgi", "app": "m:f",
                                                          "probe_supplies": value}))
        if error is None:
            failures.append(f"非法 probe_supplies（{label}）应拒 c2.interfaces_invalid，实际通过")
        elif error.code != "c2.interfaces_invalid":
            failures.append(f"非法 probe_supplies（{label}）错误码应=c2.interfaces_invalid，实际 {error.code}")
        elif "probe_supplies" not in str(getattr(error, "message", error)):
            failures.append(f"非法 probe_supplies（{label}）消息应指向 probe_supplies，实际 "
                            f"{str(getattr(error, 'message', error))[:150]}")

    # ---- ④⑤ 规范双载体锚 ----
    doc = (Path(PLATFORM) / "doc" / "三件套编写规范.md").read_text(encoding="utf-8")
    for anchor, label in (
        ("request.body", "§2.1 请求体声明范式（REQ-2）"),
        ("probe_supplies", "§2.1 探测资源供给钩子范式（REQ-3）"),
        ("占位符通用合成", "§2.1 路径参数通用化口径（REQ-1）"),
        ("缺省期望容纳", "§2.1 无声明 4xx 容纳口径（REQ-2）"),
    ):
        if anchor not in doc:
            failures.append(f"三件套编写规范.md 缺新范式锚 {anchor!r}（{label}）")
    for anchor, label in (
        ("surface", "T39 surface 键锚"),
        ('"kind"', "T39 kind 锚"),
        ("asgi", "T39 asgi 锚"),
        ("base_url", "T39 base_url 锚"),
        ("--conformance-surface", "T39 CLI 覆盖锚"),
        ("{user}", "#38① {user} 成文锚"),
        ("{name}", "#38① {name} 成文锚"),
        ("事后清理", "#38① 清理成文锚"),
    ):
        if anchor not in doc:
            failures.append(f"三件套编写规范.md 的 T39 既有锚被擦除 {anchor!r}（{label}）——"
                            "修订必须保留历史成文（失效面④）")
    settle(failures)


if __name__ == "__main__":
    main()
