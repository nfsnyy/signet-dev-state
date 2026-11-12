"""case-read-fresh：需求读面缓存失效——直改仓后同进程下一次读立即反映（#28 / AC-08）。

in-proc 直调 readmodel（临时 git 仓 + 临时 HOME；同一进程内顺序执行）——
  直读详情/列表/进度 → 直改 requirements/<id>/requirement.md（status 翻转 /
  条目增删 / source 改写，git commit 模拟 push 后形态）→ 再次直读：
  三个读面全部立即反映新内容，无需重启服务。
本用例为既有行为回归护栏：现行实现无读面缓存、应当即绿；若实现引入进程内
缓存而读前无 mtime/版本号失效校验，本用例转红。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

REQ_MD = """---
requirement_id: req-fresh-probe
title: 新鲜度探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 新鲜度探针

## 判据条目

- REQ-1：条目一。
"""


def write_requirement(repo, text):
    directory = repo / "requirements" / "req-fresh-probe"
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
    with tempfile.TemporaryDirectory(prefix="aidev-t10-fresh-") as temporary:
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

        write_requirement(repo, REQ_MD)
        git_commit_all(repo, "requirements")

        task_id = init_task(str(repo), str(Path(temporary) / "ws-fresh"),
                            "新鲜度探针", "req-fresh-probe", "nfsnyy", "nfsnyy")["task_id"]

        # 首读（建立任何潜在缓存）
        first = requirement_detail(str(repo), "req-fresh-probe")
        if not bool(first.get("status") == "confirmed"):
            failures.append(f"首读 status 应 confirmed，实际 {first.get('status')}")

        # 直改形态一：status 翻转 + 条目增删
        edited = REQ_MD.replace("status: confirmed", "status: draft").replace(
            "- REQ-1：条目一。", "- REQ-1：条目一。\n- REQ-9：直改新增条目。")
        write_requirement(repo, edited)
        git_commit_all(repo, "direct edit status+entries")
        second = requirement_detail(str(repo), "req-fresh-probe")
        if not bool(second.get("status") == "draft"):
            failures.append(f"直改 status 后同进程再读应 draft（缓存未失效？），实际 {second.get('status')}")
        entry_ids = [item["id"] if isinstance(item, dict) else item
                     for item in (second.get("entries") or [])]
        if isinstance(second.get("entries"), list) and not bool("REQ-9" in entry_ids):
            failures.append(f"直改增条目后详情应含 REQ-9，实际 {entry_ids}")

        # 直改形态二：来源改写（读面字段未实现时以原文解析兜底，字段落地后转为读面断言）
        edited2 = edited.replace("updated_at: 2026-11-12T00:00:00.000Z",
                                 "updated_at: 2026-11-12T01:00:00.000Z").replace(
            "owner: nfsnyy", "owner: nfsnyy\nsource: 走查反馈")
        write_requirement(repo, edited2)
        git_commit_all(repo, "direct edit source")
        from aidev.readmodel import parse_requirement_text
        raw_fields, _raw_body = parse_requirement_text(
            (repo / "requirements" / "req-fresh-probe" / "requirement.md").read_text(encoding="utf-8"))
        if not bool(raw_fields.get("source") == "走查反馈"):
            failures.append(f"直改 source 未落盘（setup 问题）: {raw_fields.get('source')!r}")
        third = requirement_detail(str(repo), "req-fresh-probe")
        if "source" in third:
            if not bool(third.get("source") == "走查反馈"):
                failures.append(f"直改 source 后详情应 走查反馈（读面陈旧？），实际 {third.get('source')!r}")
        else:
            pass  # source 读面字段未实现，归 case-req-source 红态覆盖

        # 列表读面即时性
        listed = [e for e in list_requirements(str(repo)) if e["requirement_id"] == "req-fresh-probe"]
        if not listed:
            failures.append("list_requirements 读不到 req-fresh-probe")
        else:
            if not bool(listed[0].get("status") == "draft"):
                failures.append(f"列表读面 status 应 draft，实际 {listed[0].get('status')}")

        # 进度读面即时性：直改回 confirmed 并造 Done 承载任务
        edited3 = edited2.replace("status: draft", "status: confirmed")
        write_requirement(repo, edited3)
        from aidev.taskfile import read_task, write_task
        task_path = repo / "tasks" / task_id / "task.md"
        metadata, task_body = read_task(task_path)
        metadata["req_items"] = ["REQ-1", "REQ-9"]
        metadata["state"] = "Done"
        write_task(task_path, metadata, task_body)
        git_commit_all(repo, "direct edit back to confirmed + done task")
        fourth = requirement_detail(str(repo), "req-fresh-probe")
        if not bool(abs(fourth.get("progress") - 1.0) < 1e-9):
            failures.append(f"进度读面应即时反映全覆盖 1.0，实际 {fourth.get('progress')}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
