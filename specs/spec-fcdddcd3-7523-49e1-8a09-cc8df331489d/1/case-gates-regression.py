"""case-gates-regression：既有 c1-c7 门族与 contract 环境语义回归护栏（AC-07，must-not，现行即绿）。

in-proc 直调 freeze_task（临时 git 仓 + 进程内临时 HOME）。断言（全部现行成立）——
  c1 族：mapping 未知条目 c1.unknown_criterion；manual 行挂用例 c1.manual_with_cases；
        safety-veto 行 manual c1.safety_veto_manual；
  c2 族：缺 operation_set c2.operation_set_missing；非 null  operation_set 缺源
        c2.operation_source_missing；
  c3 族：environment 缺 runner c3.invalid_environment；endpoints 值非字符串
        c3.invalid_environment；allowed_env 非字符串项 c3.invalid_environment；
        用例 expect 缺 exit_code c3.invalid_expectation；资产清单哈希不符
        c3.asset_hash_mismatch；
  c4 族：contract_type 非法 c4.invalid_contract_type；
  c6 族：卡面锚点未命中需求判据条目 c6.traceability_mismatch。
REQ-5 语义锚：operation_set/endpoints/allowed_env 的既有校验口径不变。
本用例起草态即绿；任何一条转红 = 实现破坏了既有门（含 conformance/接口类新门
并入 validate_three_piece 链路时误伤旧门）。
T13 实测全案 79s，提供 argv c1-c2/c3-c4/c6 三部；缺省 all 保留原样直跑。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)
SELECTED = None
SEEN = set()

REQUIREMENT_MD = """---
requirement_id: conformance-gates-probe
title: 门族探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-13T01:00:00.000Z
updated_at: 2026-11-13T01:00:00.000Z
---

# 门族探针

## 判据条目

- REQ-1：探针条目一。
- REQ-2：探针条目二。
- REQ-3：探针条目三。
- REQ-4：探针条目四。
- REQ-5：探针条目五。
"""


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def base_card(strength="must"):
    return {
        "card_id": "t12-gates-probe-card",
        "title": "门族探针卡",
        "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
        "criteria": [
            {"criterion_id": "AC-F1", "strength": strength, "reqs": ["REQ-1"],
             "text": "探针判据一。"},
        ],
    }


def base_contract(tmp):
    return {
        "contract_id": "t12-gates-probe-contract",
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


def base_mapping(manual=False, strength_row=None):
    return {
        "mapping_id": "t12-gates-probe-mapping",
        "rows": [
            {"criterion_id": "AC-F1", "manual": manual, "reqs": ["REQ-1"],
             "case_ids": [] if manual else ["case-probe"]},
        ],
    }


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


def expect_freeze_error(repository, workspace, title, card, contract, mapping, wanted_code, failures, label, mutate_metadata=None, extra_files=None):
    """以给定三件套冻结，要求以 wanted_code 拒绝；返回任务 id（无论成败）。"""
    if SELECTED is not None and label not in SELECTED:
        return None
    SEEN.add(label)
    from aidev.service import init_task
    from aidev.specs import freeze_task
    from aidev.taskfile import read_task, write_task

    created = init_task(str(repository), str(workspace), title,
                        "conformance-gates-probe", "nfsnyy", "spec-t12")
    task_id = created["task_id"]
    if mutate_metadata:
        metadata, body = read_task(Path(repository) / "tasks" / task_id / "task.md")
        mutate_metadata(metadata)
        write_task(Path(repository) / "tasks" / task_id / "task.md", metadata, body)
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
    except Exception as error:
        code = getattr(error, "code", None)
        if not bool(code == wanted_code):
            failures.append(f"{label}: 应拒 {wanted_code}，实际 {code} ({error})")
    else:
        failures.append(f"{label}: 应拒 {wanted_code}，实际冻结成功")
    return task_id


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    global SELECTED
    failures = []
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    parts = {
        "c1-c2": {"c1.unknown_criterion", "c1.manual_with_cases", "c1.safety_veto_manual",
                  "c2.operation_set_missing", "c2.operation_source_missing"},
        "c3-c4": {"c3.invalid_environment(runner)", "c3.invalid_environment(endpoints)",
                  "c3.invalid_environment(allowed_env)", "c3.invalid_expectation",
                  "c3.asset_hash_mismatch", "c4.invalid_contract_type"},
        "c6": {"c6.traceability_mismatch"},
    }
    if part != "all":
        SELECTED = parts.get(part)
        if SELECTED is None:
            print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
            sys.exit(1)
    with tempfile.TemporaryDirectory(prefix="aidev-t12-gates-") as temporary:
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
        req_dir = repo / "requirements" / "conformance-gates-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        from aidev.errors import PlatformError  # noqa: F401 （锚定错误类型可用）

        # c1.unknown_criterion：mapping 引用卡面不存在的条目
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        mapping["rows"][0]["criterion_id"] = "AC-99"
        expect_freeze_error(repo, Path(temporary) / "ws-c1u", "探针 c1u", card, contract, mapping,
                            "c1.unknown_criterion", failures, "c1.unknown_criterion")

        # c1.manual_with_cases：manual 行挂用例
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping(manual=True)
        mapping["rows"][0]["case_ids"] = ["case-probe"]
        expect_freeze_error(repo, Path(temporary) / "ws-c1m", "探针 c1m", card, contract, mapping,
                            "c1.manual_with_cases", failures, "c1.manual_with_cases")

        # c1.safety_veto_manual：safety-veto 行 manual（AC-F2 must 行挂用例，避免孤儿案）
        card = {
            "card_id": "t12-gates-probe-card",
            "title": "门族探针卡",
            "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
            "criteria": [
                {"criterion_id": "AC-F1", "strength": "safety-veto", "reqs": ["REQ-1"],
                 "text": "探针否决判据。"},
                {"criterion_id": "AC-F2", "strength": "must", "reqs": ["REQ-2"],
                 "text": "探针判据二。"},
            ],
        }
        contract = base_contract(Path(temporary))
        mapping = {
            "mapping_id": "t12-gates-probe-mapping",
            "rows": [
                {"criterion_id": "AC-F1", "manual": True, "reqs": ["REQ-1"], "case_ids": []},
                {"criterion_id": "AC-F2", "manual": False, "reqs": ["REQ-2"], "case_ids": ["case-probe"]},
            ],
        }
        expect_freeze_error(repo, Path(temporary) / "ws-c1s", "探针 c1s", card, contract, mapping,
                            "c1.safety_veto_manual", failures, "c1.safety_veto_manual")

        # c2.operation_set_missing：contract 缺 operation_set 键
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        del contract["operation_set"]
        expect_freeze_error(repo, Path(temporary) / "ws-c2o", "探针 c2o", card, contract, mapping,
                            "c2.operation_set_missing", failures, "c2.operation_set_missing")

        # c2.operation_source_missing：operation_set 非 null 但未给源
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        contract["operation_set"] = ["op-a"]
        contract["cases"][0]["operation"] = "op-a"
        expect_freeze_error(repo, Path(temporary) / "ws-c2s", "探针 c2s", card, contract, mapping,
                            "c2.operation_source_missing", failures, "c2.operation_source_missing")

        # c3.invalid_environment：environment 缺 runner
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        del contract["environment"]["runner"]
        expect_freeze_error(repo, Path(temporary) / "ws-c3r", "探针 c3r", card, contract, mapping,
                            "c3.invalid_environment", failures, "c3.invalid_environment(runner)")

        # c3.invalid_environment：endpoints 值非非空字符串
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        contract["environment"]["endpoints"] = {"board": ""}
        expect_freeze_error(repo, Path(temporary) / "ws-c3e", "探针 c3e", card, contract, mapping,
                            "c3.invalid_environment", failures, "c3.invalid_environment(endpoints)")

        # c3.invalid_environment：allowed_env 非字符串项
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        contract["environment"]["allowed_env"] = ["PATH", 42]
        expect_freeze_error(repo, Path(temporary) / "ws-c3a", "探针 c3a", card, contract, mapping,
                            "c3.invalid_environment", failures, "c3.invalid_environment(allowed_env)")

        # c3.invalid_expectation：用例 expect 缺 exit_code
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        contract["cases"][0]["expect"] = {"stdout_contains": "\"ok\": true"}
        expect_freeze_error(repo, Path(temporary) / "ws-c3x", "探针 c3x", card, contract, mapping,
                            "c3.invalid_expectation", failures, "c3.invalid_expectation")

        # c3.asset_hash_mismatch：资产清单哈希与文件实容不符（资产与 contract 同目录）
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        contract["assets"] = {"probe-asset.bin": "0" * 64}
        contract["cases"][0]["fixtures"] = ["probe-asset.bin"]
        expect_freeze_error(repo, Path(temporary) / "ws-c3h", "探针 c3h", card, contract, mapping,
                            "c3.asset_hash_mismatch", failures, "c3.asset_hash_mismatch",
                            extra_files={"probe-asset.bin": b"probe\n"})

        # c4.invalid_contract_type：contract_type 越界
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        contract["contract_type"] = "wish"
        expect_freeze_error(repo, Path(temporary) / "ws-c4t", "探针 c4t", card, contract, mapping,
                            "c4.invalid_contract_type", failures, "c4.invalid_contract_type")

        # c6.traceability_mismatch：卡面锚点未命中需求判据条目
        card, contract, mapping = base_card(), base_contract(Path(temporary)), base_mapping()
        card["criteria"][0]["reqs"] = ["REQ-9"]
        expect_freeze_error(repo, Path(temporary) / "ws-c6t", "探针 c6t", card, contract, mapping,
                            "c6.traceability_mismatch", failures, "c6.traceability_mismatch")

    if SELECTED is not None and SEEN != SELECTED:
        failures.append(f"分部 {part} 探针对齐失败：缺 {sorted(SELECTED - SEEN)}，多 {sorted(SEEN - SELECTED)}")
    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
