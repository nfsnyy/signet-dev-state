"""case-interfaces-schema：interfaces 声明 schema 良构校验入 freeze（AC-01/REQ-1，规格目标红）。

in-proc 直调 freeze_task（临时 git 仓 + 进程内临时 HOME）。
REQ-1 钉扎——contract.interfaces 段 schema：
  version 固定 1；endpoints[]（id 全声明唯一 EP-NN + method + path + auth 四系
  （anonymous/user_token/sigt/session_cookie 键恰好齐全，值为 100–599 状态码或
  其列表）+ responses.success/rejection（JSON schema 子集：type∈
  {object,array,string,integer,number,boolean,null}、required⊆properties 键、
  properties、items、const））；forms[]（id+page+fields[name/type/required]）；
  events[]（id+event_type+payload）。
拒冻口径（c2 族新门并入 validate_three_piece 链路）：
  结构非法 → c2.interfaces_invalid；id/(method,path)/page/event_type 重复
  → c2.interfaces_conflict。
本用例起草期对现行平台为规格目标红：现行 freeze 无 interfaces 校验，全部
「应拒」探针会冻结成功而记 failure（红态理由入 submit 报告）。
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: conformance-schema-probe
title: 声明 schema 探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-13T01:00:00.000Z
updated_at: 2026-11-13T01:00:00.000Z
---

# 声明 schema 探针

## 判据条目

- REQ-1：探针条目一。
- REQ-2：探针条目二。
- REQ-3：探针条目三。
- REQ-4：探针条目四。
- REQ-5：探针条目五。
"""

CARD = {
    "card_id": "t12-schema-probe-card",
    "title": "声明 schema 探针卡",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"], "text": "探针判据一。"},
    ],
}

MAPPING = {
    "mapping_id": "t12-schema-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-probe"]},
    ],
}

ERROR_SCHEMA = {
    "type": "object",
    "required": ["ok", "error"],
    "properties": {
        "ok": {"const": False},
        "error": {"type": "object", "required": ["code"],
                  "properties": {"code": {"type": "string"}}},
    },
}

VALID_INTERFACES = {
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


def base_contract():
    return {
        "contract_id": "t12-schema-probe-contract",
        "contract_type": "target",
        "operation_set": None,
        "environment": {
            "runner": "python",
            "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                            "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
            "dependency_files": [],
            "endpoints": {},
        },
        "assets": {},
        "cases": [
            {"case_id": "case-probe", "title": "探针用例",
             "command": ["python", "-c", "print('{\"ok\": true}')"],
             "fixtures": [],
             "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
        ],
    }


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


def probe(temporary, repo, label, interfaces, wanted, failures):
    """以注入 interfaces 的三件套冻结探针任务；wanted=None 表示应冻结成功。"""
    from aidev.service import init_task
    from aidev.specs import freeze_task

    workspace = Path(temporary) / ("ws-" + label)
    created = init_task(str(repo), str(workspace), "schema 探针 " + label,
                        "conformance-schema-probe", "nfsnyy", "spec-t12")
    task_id = created["task_id"]
    tmp = Path(temporary) / ("three-" + label)
    tmp.mkdir(exist_ok=True)
    card_file, contract_file, mapping_file = tmp / "card.json", tmp / "contract.json", tmp / "mapping.json"
    write_json(card_file, CARD)
    contract = base_contract()
    if interfaces is not None:
        contract["interfaces"] = interfaces
    write_json(contract_file, contract)
    write_json(mapping_file, MAPPING)
    try:
        freeze_task(str(repo), task_id, str(workspace), str(card_file), str(contract_file),
                    str(mapping_file), None, "nfsnyy", "nfsnyy")
    except Exception as error:
        if wanted is None:
            failures.append(f"{label}: 合法声明应冻结成功，实际 {getattr(error, 'code', None)} ({error})")
        elif not bool(getattr(error, "code", None) == wanted):
            failures.append(f"{label}: 应拒 {wanted}，实际 {getattr(error, 'code', None)} ({error})")
    else:
        if wanted is not None:
            failures.append(f"{label}: 应拒 {wanted}，实际冻结成功")


def invalid_variant(mutate):
    value = copy.deepcopy(VALID_INTERFACES)
    mutate(value)
    return value


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    # v2 拆分（verify 运行器每案 60s 硬顶，全量 24 探针 ~61s 贴线不稳）：按 argv[1]
    # 分部执行——core=合法+身份/auth 基础（6）、auth=授权矩阵/响应族（6）、
    # shape=schema 子集/表单/事件结构（6）、conflict=声明冲突族（5）。缺省 core。
    # T13 实测 auth 58s 超过 45s 起草阈值，再提供 auth-a/auth-b 各 3 探针；
    # 原 auth 保留直跑兼容，契约使用细分两部，探针全集不变。
    parts = {
        "core": {"valid", "type-str", "version-2", "ep-no-method", "ep-bad-method",
                 "ep-path-relative"},
        "auth": {"ep-auth-unknown-family", "ep-auth-missing-family", "ep-auth-low-code",
                 "ep-auth-string-code", "ep-no-responses", "ep-no-rejection"},
        "auth-a": {"ep-auth-unknown-family", "ep-auth-missing-family", "ep-auth-low-code"},
        "auth-b": {"ep-auth-string-code", "ep-no-responses", "ep-no-rejection"},
        "shape": {"ep-bad-schema-type", "ep-required-not-in-props", "form-field-no-required",
                  "form-field-no-name", "form-page-absolute", "event-no-payload"},
        "conflict": {"event-payload-no-type", "dup-endpoint-id", "dup-method-path",
                     "dup-form-page", "dup-event-type"},
    }
    part = sys.argv[1] if len(sys.argv) > 1 else "core"
    selected = parts.get(part)
    if selected is None:
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        sys.exit(1)
    with tempfile.TemporaryDirectory(prefix="aidev-t12-schema-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)
        git(repo, "config", "user.name", "t12-probe")
        git(repo, "config", "user.email", "t12-probe@example.invalid")
        req_dir = repo / "requirements" / "conformance-schema-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        # 合法范式（valid）与整体类型非法（type-str）为原始声明直注（不走
        # invalid_variant），经 RAW 表进入统一循环；mutate=None 且不在 RAW 时
        # 用 VALID_INTERFACES。
        RAW = {"valid": VALID_INTERFACES, "type-str": "nope"}
        cases = [
            ("valid", None, None),
            ("type-str", None, "c2.interfaces_invalid"),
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
            if label not in selected:
                continue
            if label in RAW:
                interfaces = RAW[label]
            elif mutate is None:
                interfaces = VALID_INTERFACES
            else:
                interfaces = invalid_variant(mutate)
            probe(temporary, repo, label, interfaces, wanted, failures)
        if len([label for label, _, _ in cases if label in selected]) != len(selected):
            failures.append(f"分部 {part} 探针对齐失败")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
