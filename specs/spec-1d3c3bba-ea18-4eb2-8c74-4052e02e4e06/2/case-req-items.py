"""case-req-items：派生任务记录 req_item 引用（REQ-3 / AC-01）。

in-proc 直调 service.init_task（临时 git 仓 + 临时 HOME）。断言——
  init_task 携带 req_items=["REQ-1","REQ-3"] → metadata.req_items 落账；
  缺省 → metadata.req_items == []；
  重复编号 → 去重升序；
  未知编号 REQ-9 → 会话路径拒绝 requirement.entry_not_found（details 列非法编号）；
  未确认需求 + req_items → 仍先吃派生闸门 requirement.not_confirmed；
  任务详情页任务信息区渲染承载条目编号（无引用渲染「无」）。
被测能力尚未实现：init_task 无 req_items 形参（TypeError）即红态交付。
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
requirement_id: req-items-confirmed
title: 条目引用探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 条目引用探针

## 判据条目

- REQ-1：条目一。
- REQ-2：条目二。
- REQ-3：条目三。
"""

DRAFT_MD = CONFIRMED_MD.replace("req-items-confirmed", "req-items-draft").replace(
    "status: confirmed", "status: draft")


def write_requirement(repo, requirement_id, text):
    directory = Path(repo) / "requirements" / requirement_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(text, encoding="utf-8", newline="\n")


def git_commit_all(repo, message):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t10", "-c",
                    "user.email=t10@example.invalid", "commit", "-m", message],
                   capture_output=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t10-items-") as temporary:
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
        from aidev.web import pages
        from aidev.readmodel import task_detail

        write_requirement(repo, "req-items-confirmed", CONFIRMED_MD)
        write_requirement(repo, "req-items-draft", DRAFT_MD)
        git_commit_all(repo, "requirements")

        # 形态一：合法引用落账
        workspace = Path(temporary) / "ws-ok"
        try:
            result = init_task(str(repo), str(workspace), "引用探针", "req-items-confirmed",
                               USER, USER, req_items=["REQ-1", "REQ-3"])
            task_id = result["task_id"]
        except TypeError as error:
            failures.append(f"init_task 不接受 req_items 形参（能力未实现）: {error}")
            task_id = None
        except PlatformError as error:
            failures.append(f"合法 req_items 派生被拒: {error.code} {error.message}")
            task_id = None
        if task_id:
            metadata, _body = read_task(repo / "tasks" / task_id / "task.md")
            if not bool(metadata.get("req_items") == ["REQ-1", "REQ-3"]):
                failures.append(f"metadata.req_items 应 ['REQ-1','REQ-3']，实际 {metadata.get('req_items')!r}")
            detail = task_detail(str(repo), task_id)
            if detail is None:
                failures.append("readmodel.task_detail 读不到引用探针任务")
            else:
                html = pages.render_task_detail(USER, detail)
                if "REQ-1" not in html or "REQ-3" not in html:
                    failures.append("任务详情页任务信息区未渲染承载条目编号 REQ-1/REQ-3")

        # 形态二：缺省 → []
        workspace = Path(temporary) / "ws-default"
        try:
            result = init_task(str(repo), str(workspace), "缺省引用探针", "req-items-confirmed",
                               USER, USER)
            task_default = result["task_id"]
            metadata, _body = read_task(repo / "tasks" / task_default / "task.md")
            if not bool(metadata.get("req_items") == []):
                failures.append(f"缺省 metadata.req_items 应 []，实际 {metadata.get('req_items')!r}")
            detail = task_detail(str(repo), task_default)
            if detail is None:
                failures.append("readmodel.task_detail 读不到缺省引用探针任务")
            else:
                html = pages.render_task_detail(USER, detail)
                if "REQ-1" in html and "承载条目" in html:
                    failures.append("任务详情页无引用时应渲染「无」，实际渲染了条目编号")
        except TypeError as error:
            failures.append(f"init_task 缺省形态失败（能力未实现）: {error}")

        # 形态三：重复编号去重升序
        workspace = Path(temporary) / "ws-dup"
        try:
            result = init_task(str(repo), str(workspace), "去重引用探针", "req-items-confirmed",
                               USER, USER, req_items=["REQ-3", "REQ-1", "REQ-3"])
            task_dup = result["task_id"]
            metadata, _body = read_task(repo / "tasks" / task_dup / "task.md")
            if not bool(metadata.get("req_items") == ["REQ-1", "REQ-3"]):
                failures.append(f"重复编号应去重升序为 ['REQ-1','REQ-3']，实际 {metadata.get('req_items')!r}")
        except TypeError as error:
            failures.append(f"init_task 去重形态失败（能力未实现）: {error}")
        except PlatformError as error:
            failures.append(f"去重形态不应拒绝: {error.code} {error.message}")

        # 形态四：未知编号 → requirement.entry_not_found
        workspace = Path(temporary) / "ws-unknown"
        try:
            init_task(str(repo), str(workspace), "非法引用探针", "req-items-confirmed",
                      USER, USER, req_items=["REQ-1", "REQ-9"])
            failures.append("未知编号 REQ-9 未被拒绝")
        except TypeError as error:
            failures.append(f"init_task 非法形态失败（能力未实现）: {error}")
        except PlatformError as error:
            if error.code != "requirement.entry_not_found":
                failures.append(f"未知编号错误码应 requirement.entry_not_found，实际 {error.code}")
            if "REQ-9" not in json.dumps(getattr(error, "details", None) or {}, ensure_ascii=False):
                failures.append(f"details 未列非法编号 REQ-9: {getattr(error, 'details', None)}")
        leftover = Path(temporary) / "ws-unknown"
        if leftover.exists() and any(leftover.iterdir()):
            failures.append("未知编号拒绝形态落了工作区（应零副作用）")

        # 形态五：未确认需求 + 合法引用 → 先吃派生闸门
        workspace = Path(temporary) / "ws-draft"
        try:
            init_task(str(repo), str(workspace), "未确认引用探针", "req-items-draft",
                      USER, USER, req_items=["REQ-1"])
            failures.append("未确认需求 + req_items 未被派生闸门拒绝")
        except TypeError as error:
            failures.append(f"init_task 未确认形态失败（能力未实现）: {error}")
        except PlatformError as error:
            if error.code != "requirement.not_confirmed":
                failures.append(f"未确认需求应先拒绝 requirement.not_confirmed，实际 {error.code}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
