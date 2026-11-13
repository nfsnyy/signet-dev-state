"""case-task-draft-merge：freeze/refreeze 吞并 task-draft.md（REQ-1，规格目标红）。

钉扎口径：dependency_files 声明 task-draft.md；正文按全文替换而非追加；
specification.frozen/refrozen payload 扩展 task_draft={path,sha256}，不新增事件类型；
任务包 task_md 与工作区 task.md 同步携带吞并后的正文。同内容重冻不重复追加。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: hygiene-merge-probe
title: 吞并探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-13T01:00:00.000Z
updated_at: 2026-11-13T01:00:00.000Z
---

## 判据条目

- REQ-1：吞并探针。
- REQ-2：超时探针。
- REQ-3：时长 lint 探针。
"""
DRAFT_V1 = "# 吞并夹具\n\n## 背景\n\n正文唯一标识 draft-v1。\n\n## 目标\n\n全文替换。\n"
DRAFT_V2 = "# 吞并夹具\n\n## 背景\n\n正文唯一标识 draft-v2。\n\n## 目标\n\n同内容重冻幂等。\n"
CARD = {
    "card_id": "hygiene-merge-probe-card",
    "title": "吞并探针卡",
    "verify_notes": "in-proc 临时 git 仓与临时 HOME。",
    "criteria": [{"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"], "text": "吞并探针。"}],
}
MAPPING = {
    "mapping_id": "hygiene-merge-probe-mapping",
    "rows": [{"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-probe"]}],
}


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def contract_for(draft):
    digest = hashlib.sha256(draft.encode("utf-8")).hexdigest()
    return {
        "contract_id": "hygiene-merge-probe-contract",
        "contract_type": "target",
        "operation_set": None,
        "environment": {
            "runner": "python",
            "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
            "dependency_files": ["task-draft.md"],
            "endpoints": {},
        },
        "assets": {"task-draft.md": digest},
        "cases": [{
            "case_id": "case-probe",
            "title": "空探针",
            "command": ["python", "-c", "print('{\"ok\": true}')"],
            "fixtures": [],
            "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"},
        }],
    }


def read_events(repo, task_id):
    path = Path(repo) / "events" / "events.jsonl"
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [event for event in events if event.get("task_id") == task_id]


def assert_merge(repo, workspace, task_id, version, draft, event_type, failures):
    from aidev.service import build_task_package
    from aidev.taskfile import read_task

    metadata, body = read_task(Path(repo) / "tasks" / task_id / "task.md")
    if not bool(body == draft):
        failures.append(f"{event_type}: 权威正文应等于 task-draft.md，实际 {body!r}")
    _, workspace_body = read_task(Path(workspace) / "task.md")
    if not bool(workspace_body == draft):
        failures.append(f"{event_type}: 工作区正文未同步，实际 {workspace_body!r}")
    package = build_task_package(str(repo), metadata, body)
    if not bool(package["task_md"] == draft):
        failures.append(f"{event_type}: 任务包 task_md 未携带吞并正文")
    digest = hashlib.sha256(draft.encode("utf-8")).hexdigest()
    expected = {"path": "task-draft.md", "sha256": digest}
    matching = [event for event in read_events(repo, task_id)
                if event.get("event_type") == event_type and (event.get("payload") or {}).get("version") == version]
    if not bool(len(matching) == 1):
        failures.append(f"{event_type}: v{version} 事件应恰 1 个，实际 {len(matching)}")
    elif not bool((matching[0].get("payload") or {}).get("task_draft") == expected):
        failures.append(f"{event_type}: payload.task_draft 应为 {expected}，实际 {(matching[0].get('payload') or {}).get('task_draft')}")
    spec_draft = Path(repo) / "specs" / metadata["spec_id"] / version / "task-draft.md"
    if not bool(spec_draft.is_file() and hashlib.sha256(spec_draft.read_bytes()).hexdigest() == digest):
        failures.append(f"{event_type}: dependency_files 未把 task-draft.md 按钉值带入冻结目录")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t13-merge-") as temporary:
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
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "t13-probe"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t13-probe@example.invalid"], check=True)
        req_dir = repo / "requirements" / "hygiene-merge-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "requirement"], check=True, capture_output=True)

        from aidev.service import init_task
        from aidev.specs import freeze_task, refreeze_task

        workspace = Path(temporary) / "workspace"
        created = init_task(str(repo), str(workspace), "吞并探针", "hygiene-merge-probe", "nfsnyy", "spec-t13")
        task_id = created["task_id"]
        artifacts = Path(temporary) / "artifacts"
        artifacts.mkdir()
        write_json(artifacts / "acceptance-card.json", CARD)
        write_json(artifacts / "mapping.json", MAPPING)
        draft_file = artifacts / "task-draft.md"
        draft_file.write_text(DRAFT_V1, encoding="utf-8", newline="\n")
        write_json(artifacts / "contract.json", contract_for(DRAFT_V1))
        freeze_task(str(repo), task_id, str(workspace), str(artifacts / "acceptance-card.json"),
                    str(artifacts / "contract.json"), str(artifacts / "mapping.json"), None, "nfsnyy", "nfsnyy")
        assert_merge(repo, workspace, task_id, "1", DRAFT_V1, "specification.frozen", failures)

        draft_file.write_text(DRAFT_V2, encoding="utf-8", newline="\n")
        write_json(artifacts / "contract.json", contract_for(DRAFT_V2))
        refreeze_task(str(repo), task_id, str(workspace), str(artifacts / "acceptance-card.json"),
                      str(artifacts / "contract.json"), str(artifacts / "mapping.json"), None,
                      "nfsnyy", "nfsnyy", "更新吞并正文")
        assert_merge(repo, workspace, task_id, "2", DRAFT_V2, "specification.refrozen", failures)

        refreeze_task(str(repo), task_id, str(workspace), str(artifacts / "acceptance-card.json"),
                      str(artifacts / "contract.json"), str(artifacts / "mapping.json"), None,
                      "nfsnyy", "nfsnyy", "同内容幂等探针")
        assert_merge(repo, workspace, task_id, "3", DRAFT_V2, "specification.refrozen", failures)
        if not bool(DRAFT_V2.count("正文唯一标识 draft-v2") == 1):
            failures.append("夹具自身唯一标识计数异常")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
