# -*- coding: utf-8 -*-
"""case-c2-regression-guard：既有 c2 拒绝面零回退守护 + 计数钉（REQ-13④/机测锚④）。

两部：
  1. c2 拒绝面守护：T12 冻结契约（spec-fb64d0cb v1 case-interfaces-schema）钉死的
     既有拒绝面全量重放——22 探针（1 合法 + 17 invalid + 4 conflict + 整体类型非法）
     的拒止错误码逐一断言不回退（F-07/F-08 修复不得扰动既有门语义）。
  2. 计数钉 25/12/34：aidev-operator 动词 25 / aidev-agent 动词 12（--help 枚举
     实机计数）/ 快速层 34 案（tests.run quick --collect-only）——本批为校验内修，
     三面计数均不得漂移。
"""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile

from t38_freeze_probe import (ERROR_SCHEMA, PLATFORM, full_endpoints_interfaces,
                              make_repo, probe_freeze, settle)


def t12_valid_interfaces():
    """T12 冻结契约 VALID_INTERFACES 同形（EP-01 + FORM-01 + EVT-01）。"""
    return {
        "version": 1,
        "endpoints": [
            {
                "id": "EP-01", "method": "GET", "path": "/api/probe",
                "auth": {"anonymous": [401], "user_token": [200], "sigt": [200], "session_cookie": [200]},
                "responses": {
                    "success": {"type": "object", "required": ["ok"],
                                "properties": {"ok": {"const": True}}},
                    "rejection": ERROR_SCHEMA,
                },
            }
        ],
        "forms": [
            {"id": "FORM-01", "page": "/probe", "fields": [
                {"name": "label", "type": "text", "required": True},
            ]}
        ],
        "events": [
            {"id": "EVT-01", "event_type": "probe.event",
             "payload": {"type": "object", "required": ["value"],
                         "properties": {"value": {"type": "integer"}}}}
        ],
    }


def invalid_variant(mutate):
    value = t12_valid_interfaces()
    mutate(value)
    return value


def count_cli_verbs(cli_name):
    out = subprocess.run(["python", os.path.join(PLATFORM, cli_name), "--help"],
                         capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stdout
    match = re.search(r"\{([a-z\-,]+)\}", out)
    return len([v for v in match.group(1).split(",") if v]) if match else -1


def count_quick_layer():
    out = subprocess.run(["python", "-m", "tests.run", "quick", "--collect-only"],
                         capture_output=True, text=True, encoding="utf-8",
                         errors="replace", cwd=PLATFORM).stdout
    for line in reversed(out.strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            return json.loads(line).get("count", -1)
    return -1


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t38-guard-") as temporary:
        repo = make_repo(temporary)

        def expect(label, interfaces, wanted):
            outcome, detail = probe_freeze(temporary, repo, label, interfaces)
            if wanted is None:
                if outcome != "frozen":
                    failures.append(f"{label}: 应冻结成功，实际 {outcome} {detail}")
            elif outcome == "crash":
                failures.append(f"{label}: 非平台异常逃逸 {detail}（应拒 {wanted}）")
            elif outcome != "rejected" or detail != wanted:
                failures.append(f"{label}: 应拒 {wanted}，实际 {outcome} {detail}")

        # —— 第 1 部：T12 既有拒绝面全量重放 ——
        expect("valid", t12_valid_interfaces(), None)
        expect("type-str", "nope", "c2.interfaces_invalid")
        cases = [
            ("version-2", lambda v: v.update({"version": 2}), "c2.interfaces_invalid"),
            ("ep-no-method", lambda v: v["endpoints"][0].pop("method"), "c2.interfaces_invalid"),
            ("ep-bad-method", lambda v: v["endpoints"][0].update({"method": "FETCH"}), "c2.interfaces_invalid"),
            ("ep-path-relative", lambda v: v["endpoints"][0].update({"path": "api/probe"}), "c2.interfaces_invalid"),
            ("ep-auth-unknown-family",
             lambda v: v["endpoints"][0]["auth"].update({"service_token": [200]}), "c2.interfaces_invalid"),
            ("ep-auth-missing-family",
             lambda v: v["endpoints"][0]["auth"].pop("sigt"), "c2.interfaces_invalid"),
            ("ep-auth-low-code",
             lambda v: v["endpoints"][0]["auth"].update({"anonymous": 99}), "c2.interfaces_invalid"),
            ("ep-auth-string-code",
             lambda v: v["endpoints"][0]["auth"].update({"user_token": "200"}), "c2.interfaces_invalid"),
            ("ep-no-responses",
             lambda v: v["endpoints"][0].pop("responses"), "c2.interfaces_invalid"),
            ("ep-no-rejection",
             lambda v: v["endpoints"][0]["responses"].pop("rejection"), "c2.interfaces_invalid"),
            ("ep-bad-schema-type",
             lambda v: v["endpoints"][0]["responses"]["success"].update({"type": "objcet"}),
             "c2.interfaces_invalid"),
            ("ep-required-not-in-props",
             lambda v: v["endpoints"][0]["responses"]["success"].update({"required": ["ok", "ghost"]}),
             "c2.interfaces_invalid"),
            ("form-field-no-required",
             lambda v: v["forms"][0]["fields"][0].pop("required"), "c2.interfaces_invalid"),
            ("form-field-no-name",
             lambda v: v["forms"][0]["fields"][0].pop("name"), "c2.interfaces_invalid"),
            ("form-page-absolute",
             lambda v: v["forms"][0].update({"page": "http://x/probe"}), "c2.interfaces_invalid"),
            ("event-no-payload",
             lambda v: v["events"][0].pop("payload"), "c2.interfaces_invalid"),
            ("event-payload-no-type",
             lambda v: v["events"][0]["payload"].pop("type"), "c2.interfaces_invalid"),
            ("dup-endpoint-id",
             lambda v: v["endpoints"].append(copy.deepcopy(v["endpoints"][0])), "c2.interfaces_conflict"),
            ("dup-method-path",
             lambda v: v["endpoints"].append(dict(copy.deepcopy(v["endpoints"][0]), id="EP-02")),
             "c2.interfaces_conflict"),
            ("dup-form-page",
             lambda v: v["forms"].append(copy.deepcopy(v["forms"][0])), "c2.interfaces_conflict"),
            ("dup-event-type",
             lambda v: v["events"].append(dict(copy.deepcopy(v["events"][0]), id="EVT-02")),
             "c2.interfaces_conflict"),
        ]
        for label, mutate, wanted in cases:
            expect(label, invalid_variant(mutate), wanted)

        # —— 第 2 部：计数钉 25/12/34 ——
        pins = [
            ("aidev-operator 动词数", count_cli_verbs("aidev-operator.py"), 25),
            ("aidev-agent 动词数", count_cli_verbs("aidev-agent.py"), 12),
            ("快速层案数", count_quick_layer(), 34),
        ]
        for label, actual, wanted in pins:
            if actual != wanted:
                failures.append(f"计数钉漂移：{label} 钉 {wanted}，实测 {actual}")
    settle(failures)


if __name__ == "__main__":
    main()
