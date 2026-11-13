"""case-freeze-gate：接口类任务缺省拒冻门禁 + 规范/skill 条款落盘（AC-03/REQ-3，规格目标红）。

门禁（c2 族新校验并入既有门）：
  task.md metadata interface_class=true 的任务 freeze 时 contract 必须含非空
  interfaces 段——缺省或为 null → c2.interfaces_missing 拒冻；
  非接口类（interface_class 缺省/false）interfaces 可显式 null（亦容许携带声明）。
规范/skill 机测锚（PLATFORM 工作副本只读断言）：
  doc/三件套编写规范.md 含「接口类任务」强制条款 + 「interfaces」范式 + 指向
    T12 冻结契约为示例的指引；
  skills/aidev-operator/SKILL.md 含同条款（「interfaces」+「接口类」）。
本用例起草期对现行平台为规格目标红：现行 freeze 无 interface_class 门禁
（两探针冻结成功而记 failure）、规范/skill 尚未增补（锚缺失），红态理由入
submit 报告；「非接口类 null 放行 / 接口类携带合法声明放行」两探针现行即绿，
新门落地后必须继续绿。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: conformance-gate-probe
title: 门禁探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-13T01:00:00.000Z
updated_at: 2026-11-13T01:00:00.000Z
---

# 门禁探针

## 判据条目

- REQ-1：探针条目一。
- REQ-2：探针条目二。
- REQ-3：探针条目三。
- REQ-4：探针条目四。
- REQ-5：探针条目五。
"""

CARD = {
    "card_id": "t12-gate-probe-card",
    "title": "门禁探针卡",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-3"], "text": "探针判据一。"},
    ],
}

MAPPING = {
    "mapping_id": "t12-gate-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-3"], "case_ids": ["case-probe"]},
    ],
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
                "rejection": {"type": "object", "required": ["ok", "error"],
                              "properties": {"ok": {"const": False},
                                             "error": {"type": "object"}}},
            },
        }
    ],
}


def base_contract():
    return {
        "contract_id": "t12-gate-probe-contract",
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


def probe(temporary, repo, label, interfaces, interface_class, wanted, failures):
    from aidev.service import init_task
    from aidev.specs import freeze_task
    from aidev.taskfile import read_task, write_task

    workspace = Path(temporary) / ("ws-" + label)
    created = init_task(str(repo), str(workspace), "门禁探针 " + label,
                        "conformance-gate-probe", "nfsnyy", "spec-t12")
    task_id = created["task_id"]
    if interface_class is not None:
        metadata, body = read_task(Path(repo) / "tasks" / task_id / "task.md")
        metadata["interface_class"] = interface_class
        write_task(Path(repo) / "tasks" / task_id / "task.md", metadata, body)
    tmp = Path(temporary) / ("three-" + label)
    tmp.mkdir(exist_ok=True)
    card_file, contract_file, mapping_file = tmp / "card.json", tmp / "contract.json", tmp / "mapping.json"
    write_json(card_file, CARD)
    contract = base_contract()
    if interfaces != "ABSENT":
        contract["interfaces"] = interfaces
    write_json(contract_file, contract)
    write_json(mapping_file, MAPPING)
    try:
        freeze_task(str(repo), task_id, str(workspace), str(card_file), str(contract_file),
                    str(mapping_file), None, "nfsnyy", "nfsnyy")
    except Exception as error:
        if wanted is None:
            failures.append(f"{label}: 应冻结成功，实际 {getattr(error, 'code', None)} ({error})")
        elif not bool(getattr(error, "code", None) == wanted):
            failures.append(f"{label}: 应拒 {wanted}，实际 {getattr(error, 'code', None)} ({error})")
    else:
        if wanted is not None:
            failures.append(f"{label}: 应拒 {wanted}，实际冻结成功")


def check_doc_skill_anchors(failures):
    doc = Path(PLATFORM) / "doc" / "三件套编写规范.md"
    skill = Path(PLATFORM) / "skills" / "aidev-operator" / "SKILL.md"
    for path, label in ((doc, "三件套编写规范.md"), (skill, "aidev-operator SKILL.md")):
        if not path.is_file():
            failures.append(f"{label}: 文件不存在（PLATFORM 路径异常）")
            continue
        text = path.read_text(encoding="utf-8")
        if not bool("interfaces" in text):
            failures.append(f"{label}: 缺 interfaces 条款锚（规范/skill 增补未落盘）")
        if not bool("接口类" in text):
            failures.append(f"{label}: 缺「接口类」强制条款锚（规范/skill 增补未落盘）")
    if doc.is_file():
        text = doc.read_text(encoding="utf-8")
        if not bool("T12" in text):
            failures.append("三件套编写规范.md: 缺指向 T12 冻结契约为编写范式示例的指引锚")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t12-gate-") as temporary:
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
        req_dir = repo / "requirements" / "conformance-gate-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        # 现行即绿（新门落地后必须继续绿）：非接口类显式 null 放行
        probe(temporary, repo, "null-ok", None, None, None, failures)
        # 现行即绿：接口类携带合法声明放行
        probe(temporary, repo, "declared-ok", VALID_INTERFACES, True, None, failures)

        # 规格目标红：接口类缺省（无 interfaces 键）→ c2.interfaces_missing
        probe(temporary, repo, "missing", "ABSENT", True, "c2.interfaces_missing", failures)
        # 规格目标红：接口类 interfaces=null → c2.interfaces_missing
        probe(temporary, repo, "null-missing", None, True, "c2.interfaces_missing", failures)

        # 规范/skill 条款落盘锚
        check_doc_skill_anchors(failures)

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
