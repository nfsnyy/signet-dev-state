"""case-skill-regression：skill 分发任务的既有行为不回归护栏（AC-09/REQ-1~6，现行即绿）。

in-proc 直调（临时 git 状态仓夹具 + 进程内临时 HOME）：
  · freeze 门族不变：interface_class=true 任务 contract 缺省 interfaces 段
    → c2.interfaces_missing 拒冻；非接口类 interfaces 显式 null 放行；
  · 匿名门稳定性：GET /api/health 匿名 200、GET /api/tasks 匿名 401、
    GET /api/tasks/{id}/events 匿名 401（新增公开面不得扩张既有受护端点）；
  · 事件面不变：fixture 任务 init/freeze 后事件流仅含既定类型
    （task.created / task.frozen，无 skill 相关新事件类型）。
新分发面落地后任何一处转红 = 破坏了既有门/匿名门/事件语义（AC-09 违例）。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: skill-distribution
title: t15 回归探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-16T00:00:00.000Z
updated_at: 2026-11-16T00:00:00.000Z
---

# 回归探针

## 判据条目

- REQ-1：探针条目一。
"""

CARD_ONE = {
    "card_id": "t15-reg-probe-card",
    "title": "回归探针卡",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"],
         "text": "回归探针判据一。"},
    ],
}

CONTRACT_NULL = {
    "contract_id": "t15-reg-probe-contract",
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
        {"case_id": "case-probe", "title": "回归探针用例",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

CONTRACT_ABSENT = {
    "contract_id": "t15-reg-probe-contract-ni",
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
        {"case_id": "case-probe", "title": "回归探针用例",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

MAPPING_ONE = {
    "mapping_id": "t15-reg-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe"]},
    ],
}

KNOWN_EVENT_TYPES = {
    "task.created", "task.claimed", "task.submitted", "task.implemented",
    "task.verified", "task.closed", "task.rejected", "task.frozen",
    "task.refrozen", "task.voided", "proposal.created", "proposal.applied",
    "proposal.rejected", "lease.renewed", "verification.initial",
}


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


def read_events(repo):
    path = Path(repo) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def freeze_probe(repo, workspace_root, label, contract, interface_class, failures, temporary):
    from aidev.errors import PlatformError
    from aidev.service import init_task
    from aidev.specs import freeze_task
    from aidev.taskfile import read_task, write_task

    created = init_task(str(repo), str(workspace_root / label), "回归探针 " + label,
                        "skill-distribution", "nfsnyy", "spec-t15")
    task_id = created["task_id"]
    if interface_class is not None:
        metadata, body = read_task(Path(repo) / "tasks" / task_id / "task.md")
        metadata["interface_class"] = interface_class
        write_task(Path(repo) / "tasks" / task_id / "task.md", metadata, body)
    three = Path(temporary) / ("three-" + label)
    three.mkdir(exist_ok=True)
    card_file, contract_file, mapping_file = three / "card.json", three / "contract.json", three / "mapping.json"
    write_json(card_file, CARD_ONE)
    write_json(contract_file, contract)
    write_json(mapping_file, MAPPING_ONE)
    return task_id, freeze_task, card_file, contract_file, mapping_file


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t15-reg-") as temporary:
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
        git(repo, "config", "user.name", "t15-probe")
        git(repo, "config", "user.email", "t15-probe@example.invalid")
        req_dir = repo / "requirements" / "skill-distribution"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "fixture")

        from aidev.errors import PlatformError

        # 门族不变：接口类缺省 interfaces → c2.interfaces_missing
        workspace_root = Path(temporary) / "ws"
        workspace_root.mkdir(exist_ok=True)
        task_id, freeze_task, card_file, contract_file, mapping_file = freeze_probe(
            repo, workspace_root, "missing", CONTRACT_ABSENT, True, failures, temporary)
        try:
            freeze_task(str(repo), task_id, str(workspace_root / "missing"), str(card_file),
                        str(contract_file), str(mapping_file), None, "nfsnyy", "nfsnyy")
        except PlatformError as error:
            if not bool(error.code == "c2.interfaces_missing"):
                failures.append(f"接口类缺省 interfaces 应 c2.interfaces_missing，实际 {error.code}")
        except Exception as error:  # noqa: BLE001
            failures.append(f"接口类缺省 interfaces 冻结抛 {type(error).__name__}: {error}")
        else:
            failures.append("接口类缺省 interfaces 应被 c2.interfaces_missing 拒冻，实际冻结成功")

        # 非接口类 null 放行（现行即绿，须保持）
        task_ok, freeze_ok, card_ok, contract_ok, mapping_ok = freeze_probe(
            repo, workspace_root, "null-ok", CONTRACT_NULL, None, failures, temporary)
        try:
            freeze_ok(str(repo), task_ok, str(workspace_root / "null-ok"), str(card_ok),
                      str(contract_ok), str(mapping_ok), None, "nfsnyy", "nfsnyy")
        except Exception as error:  # noqa: BLE001
            failures.append(f"非接口类 interfaces=null 应放行，实际 {type(error).__name__}: {error}")

        # 匿名门稳定性（in-proc ASGI）
        import asyncio
        from aidev.web.app import create_app
        app = create_app(str(repo))

        async def asgi_request(method, path, headers=None):
            captured = {"status": None, "body": b""}

            async def receive():
                return {"type": "http.request", "body": b"", "more_body": False}

            async def send(message):
                if message["type"] == "http.response.start":
                    captured["status"] = message["status"]
                elif message["type"] == "http.response.body":
                    captured["body"] += message.get("body", b"")

            scope = {
                "type": "http", "http_version": "1.1", "method": method, "scheme": "http",
                "path": path, "raw_path": path.encode("utf-8"), "query_string": b"",
                "root_path": "", "headers": [
                    (key.lower().encode("latin-1"), value.encode("latin-1"))
                    for key, value in (headers or {}).items()],
                "client": ("127.0.0.1", 0), "server": ("127.0.0.1", 80),
            }
            await app(scope, receive, send)
            return captured["status"], captured["body"]

        def probe(method, path, headers=None):
            return asyncio.run(asgi_request(method, path, headers))

        status, _body = probe("GET", "/api/health")
        if not bool(status == 200):
            failures.append(f"/api/health 匿名应 200，实际 {status}")
        status, _body = probe("GET", "/api/tasks")
        if not bool(status == 401):
            failures.append(f"/api/tasks 匿名应 401，实际 {status}")
        status, _body = probe("GET", f"/api/tasks/{task_ok}/events")
        if not bool(status == 401):
            failures.append(f"/api/tasks/{{id}}/events 匿名应 401，实际 {status}")

        # 事件面不变：本任务不引入新事件类型——事件流不得出现 skill/norm/material
        # 相关事件类型（既有词汇表由平台其它回归案锚定）
        suspicious = sorted({
            event.get("event_type") for event in read_events(repo)
            if event.get("event_type") and re.search(r"skill|norm|material|distribution",
                                                     str(event.get("event_type")), re.IGNORECASE)
        })
        if not bool(not suspicious):
            failures.append(f"事件流出现分发相关新事件类型: {suspicious}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
