"""case-gates-regression：AC-15 c1/c2 门族与公开面守卫回归·A 案（must-not，现行即绿）。

in-proc 直调 validate/freeze 门链（临时 git 仓 + 进程内临时 HOME，T12 同范式，
平台仓经 SIGNET_PLATFORM_REPO env 定位——零硬编码）。B 案 case-gates-regression-b 锚
c3/c4/c6 门族，探针全集两案合并保持，各自 <45s。断言（全部现行成立）——
  c1 族：mapping 未知条目 c1.unknown_criterion；manual 行挂用例 c1.manual_with_cases；
        safety-veto 行 manual c1.safety_veto_manual；
  c2 族：interface_class=true 缺 interfaces c2.interfaces_missing（T12 门，多 project 不得误伤）；
        结构非法 c2.interfaces_invalid（auth 键族缺族）；
  公开面：/api/norms/ 前缀匿名可达（T15 公开面语义保持）。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = os.environ["SIGNET_PLATFORM_REPO"]
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: t17-gates-probe
title: 门族探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-17T01:00:00.000Z
updated_at: 2026-11-17T01:00:00.000Z
---

# 门族探针

## 判据条目

- REQ-1：探针条目一。
- REQ-2：探针条目二。
- REQ-3：探针条目三。
"""

INTERFACES_VALID = {
    "version": 1,
    "endpoints": [{
        "id": "EP-01", "method": "GET", "path": "/api/health",
        "auth": {"anonymous": [200], "user_token": [200], "sigt": [200], "session_cookie": [200]},
        "responses": {
            "success": {"type": "object", "required": ["status"],
                        "properties": {"status": {"type": "string"}}},
            "rejection": {"type": "object", "required": ["ok", "error"],
                          "properties": {"ok": {"const": False},
                                         "error": {"type": "object", "required": ["code"],
                                                   "properties": {"code": {"type": "string"}}}}},
        },
    }],
    "forms": [],
    "events": [],
}


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def base_card(strength="must"):
    return {
        "card_id": "t17-gates-probe-card",
        "title": "门族探针卡",
        "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
        "criteria": [
            {"criterion_id": "AC-F1", "strength": strength, "reqs": ["REQ-1"], "text": "探针判据一。"},
        ],
    }


def base_contract():
    return {
        "contract_id": "t17-gates-probe-contract",
        "contract_type": "target",
        "operation_set": None,
        "environment": {
            "runner": "python",
            "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                            "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
            "dependency_files": [],
            "endpoints": {},
        },
        "interfaces": None,
        "assets": {},
        "cases": [
            {"case_id": "case-probe", "title": "探针用例",
             "command": ["python", "-c", "print('{\"ok\": true}')"],
             "fixtures": [], "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
        ],
    }


def base_mapping(manual=False):
    return {
        "mapping_id": "t17-gates-probe-mapping",
        "rows": [
            {"criterion_id": "AC-F1", "manual": manual, "case_ids": [] if manual else ["case-probe"]},
        ],
    }


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


def expect_freeze_error(repository, workspace, title, card, contract, mapping,
                        wanted_code, failures, label, metadata=None, extra_files=None):
    from aidev.service import init_task
    from aidev.specs import freeze_task
    from aidev.taskfile import read_task, write_task

    created = init_task(str(repository), str(workspace), title,
                        "t17-gates-probe", "nfsnyy", "spec-t17")
    task_id = created["task_id"]
    if metadata:
        meta, body = read_task(Path(repository) / "tasks" / task_id / "task.md")
        metadata(meta)
        write_task(Path(repository) / "tasks" / task_id / "task.md", meta, body)
    tmp = workspace.parent / ("three-" + task_id[-6:])
    tmp.mkdir(exist_ok=True)
    for name, content in (extra_files or {}).items():
        (tmp / name).write_bytes(content)
    card_file = tmp / "card.json"
    contract_file = tmp / "contract.json"
    mapping_file = tmp / "mapping.json"
    write_json(card_file, card)
    write_json(contract_file, contract)
    write_json(mapping_file, mapping)
    try:
        freeze_task(str(repository), task_id, str(workspace), str(card_file),
                    str(contract_file), str(mapping_file), None, "nfsnyy", "nfsnyy")
    except Exception as error:  # noqa: BLE001
        code = getattr(error, "code", None)
        if not bool(code == wanted_code):
            failures.append(f"{label}: 应拒 {wanted_code}，实际 {code} ({error})")
    else:
        failures.append(f"{label}: 应拒 {wanted_code}，实际冻结成功")
    return task_id


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t17-gates-a-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            return 1
        git(repo, "config", "user.name", "t17-probe")
        git(repo, "config", "user.email", "t17-probe@example.invalid")
        req_dir = repo / "requirements" / "t17-gates-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        def meta_interface_true(meta):
            meta["interface_class"] = True

        # c2.interfaces_missing：接口类任务缺 interfaces
        card, contract, mapping = base_card(), base_contract(), base_mapping()
        expect_freeze_error(repo, Path(temporary) / "ws-c2i", "探针 c2i", card, contract, mapping,
                            "c2.interfaces_missing", failures, "c2.interfaces_missing",
                            metadata=meta_interface_true)

        # c2.interfaces_invalid：auth 键族缺 sigt
        card, contract, mapping = base_card(), base_contract(), base_mapping()
        bad = json.loads(json.dumps(INTERFACES_VALID))
        del bad["endpoints"][0]["auth"]["sigt"]
        contract["interfaces"] = bad
        expect_freeze_error(repo, Path(temporary) / "ws-c2v", "探针 c2v", card, contract, mapping,
                            "c2.interfaces_invalid", failures, "c2.interfaces_invalid",
                            metadata=meta_interface_true)

        # c1.unknown_criterion
        card, contract, mapping = base_card(), base_contract(), base_mapping()
        mapping["rows"][0]["criterion_id"] = "AC-99"
        expect_freeze_error(repo, Path(temporary) / "ws-c1u", "探针 c1u", card, contract, mapping,
                            "c1.unknown_criterion", failures, "c1.unknown_criterion")

        # c1.manual_with_cases
        card, contract, mapping = base_card(), base_contract(), base_mapping(manual=True)
        mapping["rows"][0]["case_ids"] = ["case-probe"]
        expect_freeze_error(repo, Path(temporary) / "ws-c1m", "探针 c1m", card, contract, mapping,
                            "c1.manual_with_cases", failures, "c1.manual_with_cases")

        # c1.safety_veto_manual（AC-F2 must 行挂用例，避免孤儿案先撞门）
        card = {
            "card_id": "t17-gates-probe-card",
            "title": "门族探针卡",
            "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
            "criteria": [
                {"criterion_id": "AC-F1", "strength": "safety-veto", "reqs": ["REQ-1"],
                 "text": "探针否决判据。"},
                {"criterion_id": "AC-F2", "strength": "must", "reqs": ["REQ-2"],
                 "text": "探针判据二。"},
            ],
        }
        contract = base_contract()
        mapping = {"mapping_id": "t17-gates-probe-mapping", "rows": [
            {"criterion_id": "AC-F1", "manual": True, "case_ids": []},
            {"criterion_id": "AC-F2", "manual": False, "case_ids": ["case-probe"]}]}
        expect_freeze_error(repo, Path(temporary) / "ws-c1s", "探针 c1s", card, contract, mapping,
                            "c1.safety_veto_manual", failures, "c1.safety_veto_manual")

        # 公开面：/api/norms/ 前缀匿名可达（T15 语义保持；非 ASCII 路径经 quote 编码）
        import urllib.parse
        import urllib.request
        base = os.environ.get("SIGNET_BASE_URL")
        quoted = urllib.parse.quote("三件套编写规范.md")
        try:
            with urllib.request.urlopen(base.rstrip("/") + "/api/norms/" + quoted, timeout=30) as resp:
                if not bool(resp.status == 200):
                    failures.append(f"norms 匿名应 200，实际 {resp.status}")
        except Exception as error:  # noqa: BLE001
            failures.append(f"norms 匿名探测失败: {error}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
