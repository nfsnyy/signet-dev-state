"""case-task-draft-placeholder：无 draft 资产保留占位并渲染存档提示（REQ-1，规格目标红）。

无 task-draft.md 时 freeze 不改写正文；任务详情渲染分支增加「历史任务无说明存档」，
不是新端点/表单/事件。已有非占位正文（含历史 annex 回填）不得误报。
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
requirement_id: hygiene-placeholder-probe
title: 占位探针 fixture
status: confirmed
owner: nfsnyy
---

## 判据条目

- REQ-1：吞并探针。
- REQ-2：超时探针。
- REQ-3：时长 lint 探针。
"""
CARD = {
    "card_id": "hygiene-placeholder-card",
    "title": "占位探针卡",
    "verify_notes": "in-proc 临时 git 仓与临时 HOME。",
    "criteria": [{"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"], "text": "占位探针。"}],
}
CONTRACT = {
    "contract_id": "hygiene-placeholder-contract",
    "contract_type": "target",
    "operation_set": None,
    "environment": {
        "runner": "python",
        "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
        "dependency_files": [],
        "endpoints": {},
    },
    "assets": {},
    "cases": [{
        "case_id": "case-probe",
        "command": ["python", "-c", "print('{\"ok\": true}')"],
        "fixtures": [],
        "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"},
    }],
}
MAPPING = {
    "mapping_id": "hygiene-placeholder-mapping",
    "rows": [{"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-probe"]}],
}


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t13-placeholder-") as temporary:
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
        req_dir = repo / "requirements" / "hygiene-placeholder-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "requirement"], check=True, capture_output=True)

        from aidev.service import init_task
        from aidev.specs import freeze_task
        from aidev.taskfile import read_task
        from aidev.web.pages import render_task_detail

        workspace = Path(temporary) / "workspace"
        created = init_task(str(repo), str(workspace), "占位探针", "hygiene-placeholder-probe", "nfsnyy", "spec-t13")
        task_id = created["task_id"]
        artifacts = Path(temporary) / "artifacts"
        artifacts.mkdir()
        write_json(artifacts / "acceptance-card.json", CARD)
        write_json(artifacts / "contract.json", CONTRACT)
        write_json(artifacts / "mapping.json", MAPPING)
        _, original_body = read_task(workspace / "task.md")
        freeze_task(str(repo), task_id, str(workspace), str(artifacts / "acceptance-card.json"),
                    str(artifacts / "contract.json"), str(artifacts / "mapping.json"), None, "nfsnyy", "nfsnyy")
        metadata, body = read_task(repo / "tasks" / task_id / "task.md")
        if not bool(body == original_body and "待补充" in body):
            failures.append(f"无 draft 资产应保留占位正文，实际 {body!r}")
        detail = dict(metadata)
        detail.update({"body": body, "task_id": task_id, "events": [], "task_titles": {}})
        html = render_task_detail("nfsnyy", detail)
        if not bool("历史任务无说明存档" in html):
            failures.append("占位正文任务详情应渲染「历史任务无说明存档」提示（渲染分支未实现）")
        detail["body"] = "# 已回填说明\n\n## 背景\n\nannex 历史正文。\n"
        archived_html = render_task_detail("nfsnyy", detail)
        if not bool("历史任务无说明存档" not in archived_html):
            failures.append("非占位的 annex 回填正文不得误报无说明存档")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
