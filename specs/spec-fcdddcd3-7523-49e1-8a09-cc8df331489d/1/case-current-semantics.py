"""case-current-semantics：无 draft 的 freeze/refreeze 与 runner 现行语义护栏（绿）。

占位正文不变、无 task_draft 负载、非法重复 freeze/空 reason refreeze 原错误码、
版本递增与旧版保留、缺省 subprocess timeout=60、stdout/returncode 原样返回。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: hygiene-current-probe
title: 现行语义探针 fixture
status: confirmed
owner: nfsnyy
---

## 判据条目

- REQ-1：吞并探针。
- REQ-2：超时探针。
- REQ-3：时长 lint 探针。
"""
CARD = {
    "card_id": "hygiene-current-card",
    "title": "现行语义卡",
    "verify_notes": "in-proc 临时 git 仓与临时 HOME。",
    "criteria": [{"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"], "text": "现行语义。"}],
}
CONTRACT = {
    "contract_id": "hygiene-current-contract",
    "contract_type": "target",
    "operation_set": None,
    "environment": {
        "runner": "python",
        "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
        "dependency_files": [],
        "endpoints": {},
    },
    "assets": {},
    "cases": [{"case_id": "case-probe", "command": ["python", "-c", "print('ok')"], "fixtures": [], "expect": {"exit_code": 0, "stdout_contains": "ok"}}],
}
MAPPING = {
    "mapping_id": "hygiene-current-mapping",
    "rows": [{"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-probe"]}],
}


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t13-current-") as temporary:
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
        req_dir = repo / "requirements" / "hygiene-current-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "requirement"], check=True, capture_output=True)

        from aidev import runner
        from aidev.errors import PlatformError
        from aidev.service import init_task
        from aidev.specs import freeze_task, refreeze_task
        from aidev.taskfile import read_task

        workspace = Path(temporary) / "workspace"
        created = init_task(str(repo), str(workspace), "现行语义", "hygiene-current-probe", "nfsnyy", "spec-t13")
        task_id = created["task_id"]
        artifacts = Path(temporary) / "artifacts"
        artifacts.mkdir()
        for name, document in (("acceptance-card.json", CARD), ("contract.json", CONTRACT), ("mapping.json", MAPPING)):
            write_json(artifacts / name, document)
        _, original_body = read_task(workspace / "task.md")
        arguments = (str(repo), task_id, str(workspace), str(artifacts / "acceptance-card.json"),
                     str(artifacts / "contract.json"), str(artifacts / "mapping.json"), None, "nfsnyy", "nfsnyy")
        freeze_task(*arguments)
        metadata, body = read_task(repo / "tasks" / task_id / "task.md")
        if not bool(body == original_body and metadata["state"] == "Ready"):
            failures.append("无 draft freeze 应保持正文并进入 Ready")
        try:
            freeze_task(*arguments)
            failures.append("重复 freeze 应以 freeze.invalid_state 拒绝，实际成功")
        except PlatformError as error:
            if not bool(error.code == "freeze.invalid_state"):
                failures.append(f"重复 freeze 错误码漂移：{error.code}")
        try:
            refreeze_task(*arguments, "")
            failures.append("空 reason refreeze 应拒绝，实际成功")
        except PlatformError as error:
            if not bool(error.code == "refreeze.reason_required"):
                failures.append(f"空 reason refreeze 错误码漂移：{error.code}")
        refreeze_task(*arguments, "现行语义回归")
        metadata, body = read_task(repo / "tasks" / task_id / "task.md")
        if not bool(body == original_body and metadata["spec_pin"]["contract"]["version"] == "2"):
            failures.append("无 draft refreeze 应保持正文并递增 v2")
        if not bool((repo / "specs" / metadata["spec_id"] / "1" / "contract.json").is_file()):
            failures.append("refreeze 后 v1 冻结件未保留")
        events = [json.loads(line) for line in (repo / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        for event in events:
            if event.get("task_id") == task_id and event.get("event_type") in ("specification.frozen", "specification.refrozen"):
                if not bool("task_draft" not in (event.get("payload") or {})):
                    failures.append(f"无 draft 的 {event['event_type']} 不得伪造 task_draft 负载")

        completed = subprocess.CompletedProcess(["python"], 7, stdout="stdout-kept", stderr="stderr-kept")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SIGNET_CASE_TIMEOUT", None)
            with mock.patch.object(runner.subprocess, "run", return_value=completed) as invoked:
                returncode, stdout, stderr = runner.run_clean_command(["python", "-c", "pass"], Path(temporary), {})
        if not bool(invoked.call_args.kwargs.get("timeout") == 60):
            failures.append(f"runner 缺省 timeout 应 60，实际 {invoked.call_args.kwargs.get('timeout')}")
        if not bool((returncode, stdout, stderr) == (7, "stdout-kept", "stderr-kept")):
            failures.append("run_clean_command 的 returncode/stdout/stderr 透传漂移")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
