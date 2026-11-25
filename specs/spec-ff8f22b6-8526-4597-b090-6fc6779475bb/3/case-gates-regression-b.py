"""case-gates-regression-b：AC-15 c3/c4/c6 门族回归·B 案（must-not，现行即绿）。

in-proc 直调 validate/freeze 门链（临时 git 仓 + 进程内临时 HOME，T12 同范式，
平台仓经 SIGNET_PLATFORM_REPO env 定位——零硬编码）。A 案 case-gates-regression 锚
c1/c2 门族与公开面守卫，探针全集两案合并保持，各自 <45s。断言（全部现行成立）——
  c3 族：environment 缺 runner c3.invalid_environment；用例 expect 缺 exit_code
        c3.invalid_expectation；资产清单哈希不符 c3.asset_hash_mismatch；
  c4 族：contract_type 非法 c4.invalid_contract_type；
  c6 族：卡面锚点未命中需求判据条目 c6.traceability_mismatch。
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
    with tempfile.TemporaryDirectory(prefix="aidev-t17-gates-b-") as temporary:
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

        # c3.invalid_environment（缺 runner）
        card, contract, mapping = base_card(), base_contract(), base_mapping()
        del contract["environment"]["runner"]
        expect_freeze_error(repo, Path(temporary) / "ws-c3r", "探针 c3r", card, contract, mapping,
                            "c3.invalid_environment", failures, "c3.invalid_environment(runner)")

        # c3.invalid_expectation
        card, contract, mapping = base_card(), base_contract(), base_mapping()
        contract["cases"][0]["expect"] = {"stdout_contains": "\"ok\": true"}
        expect_freeze_error(repo, Path(temporary) / "ws-c3x", "探针 c3x", card, contract, mapping,
                            "c3.invalid_expectation", failures, "c3.invalid_expectation")

        # c3.asset_hash_mismatch
        card, contract, mapping = base_card(), base_contract(), base_mapping()
        contract["assets"] = {"probe-asset.bin": "0" * 64}
        contract["cases"][0]["fixtures"] = ["probe-asset.bin"]
        expect_freeze_error(repo, Path(temporary) / "ws-c3h", "探针 c3h", card, contract, mapping,
                            "c3.asset_hash_mismatch", failures, "c3.asset_hash_mismatch",
                            extra_files={"probe-asset.bin": b"probe\n"})

        # c4.invalid_contract_type
        card, contract, mapping = base_card(), base_contract(), base_mapping()
        contract["contract_type"] = "wishlist"
        expect_freeze_error(repo, Path(temporary) / "ws-c4t", "探针 c4t", card, contract, mapping,
                            "c4.invalid_contract_type", failures, "c4.invalid_contract_type")

        # c6.traceability_mismatch（卡面锚 REQ-9 未命中需求判据条目 REQ-1~REQ-3；
        # 两行各挂不同用例，避免 c1.duplicate_case 先撞门）
        card = base_card()
        card["criteria"] = [{"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"],
                             "text": "探针判据一。"},
                            {"criterion_id": "AC-F2", "strength": "must", "reqs": ["REQ-9"],
                             "text": "探针判据九（需求无此条目）。"}]
        contract = base_contract()
        contract["cases"].append({"case_id": "case-probe-2", "title": "探针用例二",
                                  "command": ["python", "-c", "print('{\"ok\": true}')"],
                                  "fixtures": [], "expect": {"exit_code": 0,
                                                             "stdout_contains": "\"ok\": true"}})
        mapping = {"mapping_id": "t17-gates-probe-mapping", "rows": [
            {"criterion_id": "AC-F1", "manual": False, "case_ids": ["case-probe"]},
            {"criterion_id": "AC-F2", "manual": False, "case_ids": ["case-probe-2"]}]}
        expect_freeze_error(repo, Path(temporary) / "ws-c6t", "探针 c6t", card, contract, mapping,
                            "c6.traceability_mismatch", failures, "c6.traceability_mismatch")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
