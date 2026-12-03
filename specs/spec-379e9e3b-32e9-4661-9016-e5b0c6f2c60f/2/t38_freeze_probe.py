# -*- coding: utf-8 -*-
"""T38 冻结探针公共夹具：in-proc 直调 freeze_task/refreeze_task（临时 git 仓 + 临时 HOME）。

被测平台仓一律从环境变量 SIGNET_PLATFORM_REPO 定位（规范 §2，禁硬编码绝对路径）。
探针结局三态：("frozen", None) / ("rejected", code) / ("crash", 异常)——
crash（非 PlatformError 异常逃逸，如 F-07 的 TypeError）在任何探针里都是失败，
绝不呈现为 ok:true（规范 §2.4 假绿纪律）。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = os.environ.get("SIGNET_PLATFORM_REPO")
if not PLATFORM:
    print(json.dumps({"ok": False, "stage": "fixture",
                      "failures": ["SIGNET_PLATFORM_REPO 未注入，无法定位被测平台仓"]},
                     ensure_ascii=False))
    sys.exit(1)
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: t38-freeze-probe
title: T38 interfaces 校验探针 fixture
status: confirmed
priority: P0
owner: nfsnyy
created_at: 2026-12-03T01:00:00.000Z
updated_at: 2026-12-03T01:00:00.000Z
---

# T38 探针需求

## 判据条目

- REQ-1：探针条目一。
"""

CARD = {
    "card_id": "t38-probe-card",
    "title": "T38 探针卡",
    "verify_notes": "fixture：in-proc 直调 freeze_task，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"], "text": "探针判据一。"},
    ],
}

MAPPING = {
    "mapping_id": "t38-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-probe"]},
    ],
}


def base_contract():
    return {
        "contract_id": "t38-probe-contract",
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


def make_repo(temporary):
    """临时 git 状态仓 + 进程内临时 HOME；返回 repo 路径。"""
    os.environ["HOME"] = temporary
    os.environ["USERPROFILE"] = temporary
    os.environ["HOMEDRIVE"] = "C:"
    os.environ["HOMEPATH"] = temporary
    repo = Path(temporary) / "repo"
    repo.mkdir()
    init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
    if init.returncode != 0:
        raise RuntimeError("git init 失败: " + init.stderr)
    git(repo, "config", "user.name", "t38-probe")
    git(repo, "config", "user.email", "t38-probe@example.invalid")
    req_dir = repo / "requirements" / "t38-freeze-probe"
    req_dir.mkdir(parents=True)
    (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "requirement")
    return repo


def make_task(temporary, repo, label, interface_class=False):
    """建 Draft 探针任务；interface_class=True 时补写 task.md frontmatter。"""
    from aidev.service import init_task
    from aidev.taskfile import read_task, write_task

    workspace = Path(temporary) / ("ws-" + label)
    created = init_task(str(repo), str(workspace), "T38 探针 " + label,
                        "t38-freeze-probe", "nfsnyy", "spec-t38")
    task_id = created["task_id"]
    if interface_class:
        task_file = repo / "tasks" / task_id / "task.md"
        metadata, body = read_task(task_file)
        metadata["interface_class"] = True
        write_task(task_file, metadata, body)
    return task_id


def write_three_piece(temporary, label, interfaces, card=None):
    """落三件套文件；interfaces 为 None 时 contract 不携 interfaces 键。
    返回 (card_file, contract_file, mapping_file)。"""
    tmp = Path(temporary) / ("three-" + label)
    tmp.mkdir(exist_ok=True)
    card_file, contract_file, mapping_file = tmp / "card.json", tmp / "contract.json", tmp / "mapping.json"
    write_json(card_file, card or CARD)
    contract = base_contract()
    if interfaces is not None:
        contract["interfaces"] = interfaces
    write_json(contract_file, contract)
    write_json(mapping_file, MAPPING)
    return card_file, contract_file, mapping_file


def probe_freeze(temporary, repo, label, interfaces, interface_class=False):
    """冻结探针。返回 ("frozen", None) / ("rejected", code) / ("crash", repr)。"""
    from aidev.errors import PlatformError
    from aidev.specs import freeze_task

    task_id = make_task(temporary, repo, label, interface_class=interface_class)
    card_file, contract_file, mapping_file = write_three_piece(temporary, label, interfaces)
    try:
        freeze_task(str(repo), task_id, None, str(card_file), str(contract_file),
                    str(mapping_file), None, "nfsnyy", "nfsnyy")
    except PlatformError as error:
        return "rejected", error.code
    except Exception as error:  # noqa: BLE001 —— 非平台异常逃逸=crash（F-07 形态）
        return "crash", f"{type(error).__name__}: {error}"
    return "frozen", None


ERROR_SCHEMA = {
    "type": "object",
    "required": ["ok", "error"],
    "properties": {
        "ok": {"const": False},
        "error": {"type": "object", "required": ["code"],
                  "properties": {"code": {"type": "string"}}},
    },
}


def full_endpoints_interfaces():
    """裁剪自 novel-platform-foundation draft 契约的完整 endpoints 声明（蓝本 EP-01/EP-03，
    脱敏裁剪：type-as-list 归一为单类型——联合类型处置归 case-type-as-list 按裁决项-1 断言）。
    覆盖：路径模板 {work_id}、嵌套 properties/required⊆properties、const、auth 矩阵、
    空 forms/events 列表（修复后必须仍为合法形态）。"""
    return {
        "version": 1,
        "endpoints": [
            {
                "id": "EP-01", "method": "POST", "path": "/api/v1/works",
                "auth": {"anonymous": 401, "user_token": 201, "sigt": 401, "session_cookie": 401},
                "responses": {
                    "success": {"type": "object", "required": ["ok", "result"],
                                "properties": {"ok": {"const": True},
                                               "result": {"type": "object",
                                                          "required": ["work_id", "initial_version"],
                                                          "properties": {"work_id": {"type": "string"},
                                                                         "initial_version": {"type": "object"}}}}},
                    "rejection": ERROR_SCHEMA,
                },
            },
            {
                "id": "EP-02", "method": "GET", "path": "/api/v1/works/{work_id}/overview",
                "auth": {"anonymous": 401, "user_token": 200, "sigt": 401, "session_cookie": 401},
                "responses": {
                    "success": {"type": "object", "required": ["ok", "result"],
                                "properties": {"ok": {"const": True},
                                               "result": {"type": "object",
                                                          "required": ["pending_issues", "stockpile"],
                                                          "properties": {"pending_issues": {"type": "array"},
                                                                         "stockpile": {"type": "object"}}}}},
                    "rejection": ERROR_SCHEMA,
                },
            },
            {
                "id": "EP-03", "method": "GET", "path": "/api/health",
                "auth": {"anonymous": 200, "user_token": 200, "sigt": 200, "session_cookie": 200},
                "responses": {
                    "success": {"type": "object", "required": ["ok"],
                                "properties": {"ok": {"const": True}}},
                    "rejection": ERROR_SCHEMA,
                },
            },
        ],
        "forms": [],
        "events": [],
    }


def settle(failures):
    """统一 JSON 结算：末行终态 verdict，ok:true 仅 assert 阶段。"""
    if failures:
        print(json.dumps({"ok": False, "stage": "assert", "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "stage": "assert"}, ensure_ascii=False))
