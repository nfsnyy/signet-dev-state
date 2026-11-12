"""case-entry-progress：进度=条目覆盖率口径（REQ-4 / AC-03）。

in-proc 直调（临时 git 仓 + 临时 HOME）：直写任务 task.md frontmatter 改状态，
断言 list_requirements / requirement_detail 的 progress 与条目推导状态——
  无承载任务 → progress=0，条目 已确认（需求 confirmed）；
  承载任务未 Done → 条目 已派生；
  承载任务全 Done → 条目 已覆盖，progress=已覆盖数/条目总数；
  Void 承载任务不计入；
  回归：任务全 Done 但未覆盖全部条目 → progress 不得为 1（旧任务数口径退场）。
被测能力尚未实现：progress 仍是任务数口径 / 负载缺条目状态字段即红态。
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

REQ_MD = """---
requirement_id: req-progress-main
title: 进度探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 进度探针

## 判据条目

- REQ-1：条目一。
- REQ-2：条目二。
"""

REQ3_MD = REQ_MD.replace("req-progress-main", "req-progress-three").replace(
    "- REQ-2：条目二。", "- REQ-2：条目二。\n- REQ-3：条目三。")


def write_requirement(repo, requirement_id, text):
    directory = Path(repo) / "requirements" / requirement_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(text, encoding="utf-8", newline="\n")


def git_commit_all(repo, message):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t10", "-c",
                    "user.email=t10@example.invalid", "commit", "-m", message],
                   capture_output=True)


def set_task_state(repo, task_id, state):
    """直写任务 task.md frontmatter 的 state（等价于账本演进后的读面）。"""
    from aidev.taskfile import read_task, write_task
    path = Path(repo) / "tasks" / task_id / "task.md"
    metadata, body = read_task(path)
    metadata["state"] = state
    write_task(path, metadata, body)


def init_with_items(repo, temporary, name, requirement_id, items):
    """设定桩：优先 init_task(req_items=…)（实现后）；现行退回直写 metadata。"""
    from aidev.service import init_task
    from aidev.taskfile import read_task, write_task
    workspace = Path(temporary) / ("ws-setup-" + name)
    try:
        return init_task(str(repo), str(workspace), name, requirement_id, USER, USER,
                         req_items=items)["task_id"]
    except TypeError:
        task_id = init_task(str(repo), str(workspace), name, requirement_id, USER, USER)["task_id"]
        path = Path(repo) / "tasks" / task_id / "task.md"
        metadata, body = read_task(path)
        metadata["req_items"] = items
        write_task(path, metadata, body)
        return task_id


def entry_status_map(detail):
    try:
        trace = detail["entries_trace"]
    except KeyError:
        return None
    return {item["id"]: item.get("status") for item in trace}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t10-progress-") as temporary:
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

        from aidev.readmodel import list_requirements, requirement_detail
        from aidev.service import init_task

        write_requirement(repo, "req-progress-main", REQ_MD)
        write_requirement(repo, "req-progress-three", REQ3_MD)
        git_commit_all(repo, "requirements")

        def progress_of(requirement_id):
            detail = requirement_detail(str(repo), requirement_id)
            return None if detail is None else detail.get("progress")

        # 形态一：无承载任务 → 0，条目 已确认
        detail = requirement_detail(str(repo), "req-progress-main")
        if not bool(detail.get("progress") == 0):
            failures.append(f"无承载任务 progress 应 0，实际 {detail.get('progress')}")
        statuses = entry_status_map(detail)
        if statuses is None:
            failures.append("requirement_detail 负载缺 entries_trace（条目状态未实现）")
        elif not bool(statuses == {"REQ-1": "已确认", "REQ-2": "已确认"}):
            failures.append(f"无承载任务条目状态应全 已确认，实际 {statuses}")

        # 形态二：REQ-1 承载任务 Draft → REQ-1 已派生，progress 0
        task_a = init_with_items(str(repo), temporary, "进度探针A", "req-progress-main", ["REQ-1"])
        detail = requirement_detail(str(repo), "req-progress-main")
        statuses = entry_status_map(detail)
        if statuses is not None and not bool(statuses.get("REQ-1") == "已派生"):
            failures.append(f"承载任务 Draft 时 REQ-1 应 已派生，实际 {statuses.get('REQ-1')}")
        if not bool(detail.get("progress") == 0):
            failures.append(f"条目未覆盖 progress 应 0，实际 {detail.get('progress')}")

        # 形态三：task_a Done → REQ-1 已覆盖，progress 0.5
        set_task_state(repo, task_a, "Done")
        detail = requirement_detail(str(repo), "req-progress-main")
        statuses = entry_status_map(detail)
        if statuses is not None and not bool(statuses.get("REQ-1") == "已覆盖"):
            failures.append(f"承载任务 Done 后 REQ-1 应 已覆盖，实际 {statuses.get('REQ-1')}")
        if not bool(abs(detail.get("progress") - 0.5) < 1e-9):
            failures.append(f"覆盖 1/2 条目 progress 应 0.5，实际 {detail.get('progress')}")

        # 形态四：REQ-2 承载任务 Void → 仍 0.5（Void 不计入）
        task_b = init_with_items(str(repo), temporary, "进度探针B", "req-progress-main", ["REQ-2"])
        set_task_state(repo, task_b, "Void")
        detail = requirement_detail(str(repo), "req-progress-main")
        if not bool(abs(detail.get("progress") - 0.5) < 1e-9):
            failures.append(f"Void 承载任务不应影响口径，progress 应仍 0.5，实际 {detail.get('progress')}")

        # 形态五：REQ-2 承载任务 Done → 1.0
        set_task_state(repo, task_b, "Done")
        detail = requirement_detail(str(repo), "req-progress-main")
        if not bool(abs(detail.get("progress") - 1.0) < 1e-9):
            failures.append(f"全条目覆盖 progress 应 1.0，实际 {detail.get('progress')}")

        # 形态六：回归——三条目需求只覆盖 REQ-1 且全 Done → 1/3，不得为 1
        task_c = init_with_items(str(repo), temporary, "进度探针C", "req-progress-three", ["REQ-1"])
        set_task_state(repo, task_c, "Done")
        detail = requirement_detail(str(repo), "req-progress-three")
        if not bool(abs(detail.get("progress") - (1 / 3)) < 1e-9):
            failures.append(
                f"回归断言：任务全 Done 未全覆盖条目 progress 应 1/3，实际 {detail.get('progress')}（旧任务数口径？）")
        listed = [e for e in list_requirements(str(repo)) if e["requirement_id"] == "req-progress-three"]
        if not listed:
            failures.append("list_requirements 缺 req-progress-three")
        elif not bool(abs(listed[0]["progress"] - (1 / 3)) < 1e-9):
            failures.append(f"列表页口径应同为条目覆盖率 1/3，实际 {listed[0]['progress']}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
