# -*- coding: utf-8 -*-
"""case-surface-schema-c2：surface 键 c2 schema 校验 + 编写规范 §2.1 同步（REQ-14⑤，AC-04 红→绿）。

探针（F-08 教训：必备键/类型校验一次到位）：
① 良构声明通过 validate_interfaces：kind=asgi（app+credentials）、kind=asgi 省略
   credentials（合法=全族占位，裁决 C）、kind=http（base_url）；
② 非法声明逐条拒 c2.interfaces_invalid 且消息指向 interfaces.surface.<键>：
   surface 非 object / 缺 kind / 未知 kind / 未知键 / asgi 缺 app / app 非
   module:attr 形态 / http 缺 base_url / base_url 非 http(s) URL；
③ 规范文档同步：doc/三件套编写规范.md §2.1 含 surface 键范式锚（"surface"、
   "kind"、asgi/http 两 kind 字样）与 CLI/env 覆盖通道锚（--conformance-surface）；
④ 搭车 #38① 成文锚：§2.1（或同文档）含 T23 写端点探测方法学锚——{user}/{name}
   模板、最小合法请求体、探测账号事后清理。
红态根因：validate_interfaces 现不认 surface 键（非法形态不拒）；规范文档无锚。
"""
import sys
from pathlib import Path

from t39_probe import PLATFORM, interfaces_document, settle

GOOD_ASGI = {"kind": "asgi", "app": "novel_platform.web:build_app",
             "credentials": "novel_platform.testing:probe_credentials"}
GOOD_ASGI_NO_CRED = {"kind": "asgi", "app": "novel_platform.web:build_app"}
GOOD_HTTP = {"kind": "http", "base_url": "http://127.0.0.1:8100"}

BAD_SURFACES = [
    ("surface 非 object", "asgi",
     "interfaces.surface"),
    ("缺 kind", {"app": "m:f"}, "kind"),
    ("未知 kind", {"kind": "wsgi", "app": "m:f"}, "kind"),
    ("未知键", {"kind": "http", "base_url": "http://x", "extra": 1}, "extra"),
    ("asgi 缺 app", {"kind": "asgi", "credentials": "m:f"}, "app"),
    ("app 非 module:attr 形态", {"kind": "asgi", "app": "no_colon_here"}, "app"),
    ("http 缺 base_url", {"kind": "http"}, "base_url"),
    ("base_url 非 http(s) URL", {"kind": "http", "base_url": "ftp://x"}, "base_url"),
]


def validate(interfaces):
    """返回 None（通过）或 PlatformError。"""
    from aidev.specs import validate_interfaces
    from aidev.errors import PlatformError
    try:
        validate_interfaces(interfaces)
        return None
    except PlatformError as error:
        return error


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []

    # 探针①：良构声明通过
    for label, surface in (("kind=asgi 全键", GOOD_ASGI),
                           ("kind=asgi 省略 credentials", GOOD_ASGI_NO_CRED),
                           ("kind=http", GOOD_HTTP)):
        error = validate(interfaces_document([], surface=surface))
        if error is not None:
            failures.append(f"良构 surface（{label}）应通过 c2，实际 {error.code}: "
                            f"{str(getattr(error, 'message', error))[:160]}")

    # 探针②：非法声明逐条拒 + 消息指向声明键
    for label, surface, key_anchor in BAD_SURFACES:
        error = validate(interfaces_document([], surface=surface))
        if error is None:
            failures.append(f"非法 surface（{label}）应拒 c2.interfaces_invalid，实际通过")
            continue
        if error.code != "c2.interfaces_invalid":
            failures.append(f"非法 surface（{label}）错误码应=c2.interfaces_invalid，实际 {error.code}")
            continue
        message = str(getattr(error, "message", error))
        if "surface" not in message or key_anchor not in message:
            failures.append(f"非法 surface（{label}）错误消息应指向 interfaces.surface.{key_anchor}，实际 {message[:160]}")

    # 探针③④：规范文档锚
    doc = (Path(PLATFORM) / "doc" / "三件套编写规范.md").read_text(encoding="utf-8")
    for anchor, label in (
        ("surface", "§2.1 surface 键范式"),
        ('"kind"', "§2.1 surface kind 键"),
        ("asgi", "§2.1 asgi kind"),
        ("base_url", "§2.1 http kind base_url"),
        ("--conformance-surface", "§2.1 CLI 覆盖通道"),
        ("{user}", "#38① 写端点 {user} 模板成文"),
        ("{name}", "#38① 写端点 {name} 模板成文"),
        ("事后清理", "#38① 探测账号事后清理成文"),
    ):
        if anchor not in doc:
            failures.append(f"三件套编写规范.md 缺锚 {anchor!r}（{label}）")
    settle(failures)


if __name__ == "__main__":
    main()
