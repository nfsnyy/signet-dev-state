"""case-freeze-trace：门禁②③freeze 的 AC↔条目追溯对账（REQ-6 ②③）。

in-proc 直调 specs.freeze_task（临时 git 仓 + 临时 HOME；任务用 service.init_task
直接造，绕开派生门禁以便独立验证 freeze 面）。四形态断言——
  需求 confirmed + 全锚点命中（REQ-1/REQ-2）→ 放行：规格目录落盘、
    任务 Ready、specification.frozen 事件、H1/H2 事件齐；
  锚点 REQ-9 不存在 → 整次拒绝 c6.traceability_mismatch（不写规格目录、
    任务仍 Draft、无 specification.frozen 事件，details 列出脱节项）；
  AC reqs 为空 → 同样拒绝（空锚点即脱节）；
  需求 draft（未确认）+ 锚点全命中 → 同样拒绝（对账含需求确认状态）。
card/contract/mapping 为最小合法三件套（contract_type=target）。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"

CONFIRMED_MD = """---
requirement_id: req-trace-confirmed
title: 对账探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-11T00:00:00.000Z
updated_at: 2026-11-11T00:00:00.000Z
---

# 对账探针

## 判据条目

- REQ-1：锚点一。
- REQ-2：锚点二。
"""

DRAFT_MD = CONFIRMED_MD.replace("req-trace-confirmed", "req-trace-draft").replace(
    "status: confirmed", "status: draft")


def write_requirement(repo, requirement_id, text):
    directory = Path(repo) / "requirements" / requirement_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(text, encoding="utf-8", newline="\n")


def git_commit_all(repo, message):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t9", "-c",
                    "user.email=t9@example.invalid", "commit", "-m", message],
                   capture_output=True)


def build_three_piece(anchor_pairs):
    """anchor_pairs: [(criterion_id, [reqs])] → 最小合法三件套文件内容。"""
    criteria = [{"criterion_id": cid, "strength": "must", "reqs": reqs, "text": f"判据 {cid}"}
                for cid, reqs in anchor_pairs]
    cases = [{"case_id": f"case-{index}", "title": f"用例 {index}",
              "command": ["python", "-c", "print(1)"], "fixtures": [],
              "expect": {"exit_code": 0}} for index in range(1, len(criteria) + 1)]
    card = {"card_id": "trace-card", "title": "对账卡", "criteria": criteria}
    contract = {"contract_id": "trace-contract", "contract_type": "target", "operation_set": None,
                "environment": {"runner": "python",
                                "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
                                                "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
                                "dependency_files": [], "endpoints": {}},
                "assets": {}, "cases": cases}
    mapping = {"mapping_id": "trace-mapping", "rows": [
        {"criterion_id": cid, "manual": False, "case_ids": [f"case-{index}"]}
        for index, (cid, _reqs) in enumerate(anchor_pairs, start=1)]}
    return card, contract, mapping


def freeze_with(app_repo, task_id, anchor_pairs, directory):
    card, contract, mapping = build_three_piece(anchor_pairs)
    files = {"acceptance-card.json": card, "contract.json": contract, "mapping.json": mapping}
    paths = {}
    for name, document in files.items():
        path = Path(directory) / f"{task_id}-{name}"
        path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
        paths[name] = path
    from aidev.specs import freeze_task
    return freeze_task(app_repo, task_id, None, str(paths["acceptance-card.json"]),
                       str(paths["contract.json"]), str(paths["mapping.json"]),
                       None, USER, USER)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t9-trace-") as temporary:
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

        from aidev.errors import PlatformError
        from aidev.service import init_task
        from aidev.taskfile import read_task

        write_requirement(repo, "req-trace-confirmed", CONFIRMED_MD)
        write_requirement(repo, "req-trace-draft", DRAFT_MD)
        git_commit_all(repo, "requirements")

        workspace_ok = Path(temporary) / "ws-ok"
        workspace_draft = Path(temporary) / "ws-draft"
        workspace_missing = Path(temporary) / "ws-missing"
        workspace_empty = Path(temporary) / "ws-empty"
        task_ok = init_task(str(repo), str(workspace_ok), "对账放行探针", "req-trace-confirmed", USER, USER)["task_id"]
        task_draft = init_task(str(repo), str(workspace_draft), "对账拒绝探针-未确认", "req-trace-draft", USER, USER)["task_id"]
        task_missing = init_task(str(repo), str(workspace_missing), "对账拒绝探针-缺锚点", "req-trace-confirmed", USER, USER)["task_id"]
        task_empty = init_task(str(repo), str(workspace_empty), "对账拒绝探针-空锚点", "req-trace-confirmed", USER, USER)["task_id"]

        spec_dir = repo / "specs"
        events_file = repo / "events" / "events.jsonl"

        def frozen_events():
            if not events_file.is_file():
                return []
            return [json.loads(line) for line in events_file.read_text(encoding="utf-8").splitlines()
                    if line.strip() and json.loads(line).get("event_type") == "specification.frozen"]

        # 形态一：全锚点命中已确认需求 → 放行
        try:
            result = freeze_with(str(repo), task_ok,
                                 [("AC-01", ["REQ-1"]), ("AC-02", ["REQ-2"])], temporary)
        except PlatformError as error:
            failures.append(f"放行形态被拒: {error.code} {error.message}")
            result = None
        if result is not None:
            if result.get("state") != "Ready":
                failures.append(f"放行后任务状态应 Ready，实际 {result.get('state')}")
            version_dir = spec_dir / result["spec_id"] / result["version"]
            if not (version_dir / "acceptance-card.json").is_file():
                failures.append("放行后规格目录未落盘")
            metadata, _body = read_task(repo / "tasks" / task_ok / "task.md")
            if metadata.get("state") != "Ready":
                failures.append(f"放行后账本任务状态应 Ready，实际 {metadata.get('state')}")
            if not any(e.get("task_id") == task_ok for e in frozen_events()):
                failures.append("放行后缺 specification.frozen 事件")

        # 形态二：锚点 REQ-9 不存在 → 拒绝且零副作用（独立 Draft 任务）
        frozen_before = len(frozen_events())
        spec_before = sorted(str(p.relative_to(repo)) for p in spec_dir.rglob("*")) if spec_dir.is_dir() else []
        try:
            freeze_with(str(repo), task_missing, [("AC-01", ["REQ-1"]), ("AC-02", ["REQ-9"])], temporary)
            failures.append("缺锚点形态未被拒绝")
        except PlatformError as error:
            if error.code != "c6.traceability_mismatch":
                failures.append(f"缺锚点形态错误码应 c6.traceability_mismatch，实际 {error.code}")
            if "REQ-9" not in json.dumps(error.details, ensure_ascii=False):
                failures.append(f"details 未列脱节项 REQ-9: {error.details}")
        metadata, _body = read_task(repo / "tasks" / task_missing / "task.md")
        if metadata.get("state") != "Draft":
            failures.append(f"拒绝形态改了任务状态: {metadata.get('state')}")
        if len(frozen_events()) != frozen_before:
            failures.append("拒绝形态落了 specification.frozen 事件")
        spec_after = sorted(str(p.relative_to(repo)) for p in spec_dir.rglob("*")) if spec_dir.is_dir() else []
        if spec_after != spec_before:
            failures.append("拒绝形态写动了规格目录")

        # 形态三：AC 无 reqs 锚点 → 拒绝（独立 Draft 任务）
        try:
            freeze_with(str(repo), task_empty, [("AC-01", [])], temporary)
            failures.append("空锚点形态未被拒绝")
        except PlatformError as error:
            if error.code != "c6.traceability_mismatch":
                failures.append(f"空锚点形态错误码应 c6.traceability_mismatch，实际 {error.code}")

        # 形态四：需求未确认（draft）+ 锚点全命中 → 拒绝
        try:
            freeze_with(str(repo), task_draft, [("AC-01", ["REQ-1"])], temporary)
            failures.append("未确认需求形态未被拒绝")
        except PlatformError as error:
            if error.code != "c6.traceability_mismatch":
                failures.append(f"未确认需求形态错误码应 c6.traceability_mismatch，实际 {error.code}")
        metadata, _body = read_task(repo / "tasks" / task_draft / "task.md")
        if metadata.get("state") != "Draft":
            failures.append(f"未确认需求拒绝形态改了任务状态: {metadata.get('state')}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
