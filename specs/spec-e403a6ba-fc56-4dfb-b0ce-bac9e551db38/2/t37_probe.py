# -*- coding: utf-8 -*-
"""T37 冻结探针公共夹具：in-proc 服务（uvicorn 临时端口）+ 临时 git 状态仓 + 临时 HOME。

被测平台仓一律从环境变量 SIGNET_PLATFORM_REPO 定位（规范 §2，禁硬编码绝对路径）。
全部用例零外部服务依赖：不连 8000、不写真实状态仓、不碰真实 HOME。
探针结局统一 JSON 结算：ok:true 仅 stage=assert；fixture 前置失败 ok:false+stage=fixture
（规范 §2.4 假绿纪律）。
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PLATFORM = os.environ.get("SIGNET_PLATFORM_REPO")
if not PLATFORM:
    print(json.dumps({"ok": False, "stage": "fixture",
                      "failures": ["SIGNET_PLATFORM_REPO 未注入，无法定位被测平台仓"]},
                     ensure_ascii=False))
    sys.exit(1)
sys.path.insert(0, PLATFORM)

_SERVER = None


def isolate_home(temporary):
    """进程内临时 HOME（Windows 读 USERPROFILE、Linux 读 HOME，双覆盖）。"""
    os.environ["HOME"] = str(temporary)
    os.environ["USERPROFILE"] = str(temporary)


def start_service(default_repo=None):
    """in-proc uvicorn 临时端口实例；default_repo=None 即未绑定宿主。"""
    global _SERVER
    import uvicorn

    from aidev.web.app import create_app

    saved = {}
    for name in ("SIGNET_STATE_REPO", "SIGNET_PLATFORM_REPO"):
        if name in os.environ:
            saved[name] = os.environ.pop(name)
    try:
        application = create_app(default_repo) if default_repo else create_app()
    finally:
        os.environ.update(saved)
    config = uvicorn.Config(application, host="127.0.0.1", port=0, log_level="warning")
    _SERVER = uvicorn.Server(config)
    thread = threading.Thread(target=_SERVER.run, daemon=True, name="t37-probe-service")
    thread.start()
    deadline = time.time() + 15
    while not _SERVER.started:
        if time.time() > deadline:
            raise RuntimeError("探针服务 15s 内未就绪")
        time.sleep(0.02)
    port = _SERVER.servers[0].sockets[0].getsockname()[1]
    return f"http://127.0.0.1:{port}"


def stop_service():
    global _SERVER
    if _SERVER is not None:
        _SERVER.should_exit = True
        _SERVER = None


def http(method, url, body=None, headers=None, form=None, timeout=30):
    """极简 HTTP 客户端（stdlib）。返回 (status, headers, bytes)。"""
    data = None
    headers = dict(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
    elif body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers or {}), error.read()


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


REQUIREMENT_MD = """---
requirement_id: t37-probe
title: T37 operator 上岗自举探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-12-03T01:00:00.000Z
updated_at: 2026-12-03T01:00:00.000Z
---

# T37 探针需求

## 判据条目

- REQ-1：探针条目一。
"""

PROBE_CARD = {
    "card_id": "t37-probe-card",
    "title": "T37 探针卡",
    "verify_notes": "fixture：in-proc freeze，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"], "text": "探针判据一。"},
    ],
}

PROBE_MAPPING = {
    "mapping_id": "t37-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-probe"]},
    ],
}


def probe_contract():
    return {
        "contract_id": "t37-probe-contract",
        "contract_type": "target",
        "operation_set": None,
        "interfaces": None,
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


def make_ledger(temporary):
    """临时 git 状态仓（含 init_repository 账本骨架 + confirmed 探针需求）。"""
    from aidev.service.ledger import init_repository

    repo = Path(temporary) / "repo"
    repo.mkdir()
    init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
    if init.returncode != 0:
        raise RuntimeError("git init 失败: " + init.stderr)
    git(repo, "config", "user.name", "t37-probe")
    git(repo, "config", "user.email", "t37-probe@example.invalid")
    init_repository(str(repo), "nfsnyy", name="t37-probe", owner="nfsnyy")
    req_dir = repo / "requirements" / "t37-probe"
    req_dir.mkdir(parents=True, exist_ok=True)
    (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "probe requirement", check=False)
    return repo


def make_frozen_task(temporary, repo, label):
    """建 Draft 任务并冻结探针三件套（veto 探针需要 spec_pin）；返回 (task_id, 三件套路径)。"""
    from aidev.service import init_task
    from aidev.specs import freeze_task

    workspace = Path(temporary) / ("ws-" + label)
    created = init_task(str(repo), str(workspace), "T37 探针 " + label,
                        "t37-probe", "nfsnyy", "spec-t37")
    task_id = created["task_id"]
    tmp = Path(temporary) / ("three-" + label)
    tmp.mkdir(exist_ok=True)
    card_file, contract_file, mapping_file = tmp / "card.json", tmp / "contract.json", tmp / "mapping.json"
    write_json(card_file, PROBE_CARD)
    write_json(contract_file, probe_contract())
    write_json(mapping_file, PROBE_MAPPING)
    freeze_task(str(repo), task_id, None, str(card_file), str(contract_file),
                str(mapping_file), None, "nfsnyy", "nfsnyy")
    return task_id, (card_file, contract_file, mapping_file)


def settle(failures):
    """统一 JSON 结算：末行终态 verdict，ok:true 仅 assert 阶段。"""
    if failures:
        print(json.dumps({"ok": False, "stage": "assert", "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "stage": "assert"}, ensure_ascii=False))
