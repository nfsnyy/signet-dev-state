"""case-evidence-legacy：历史任务不追溯（REQ-5 / AC-05）。

in-proc 直调读面渲染（临时 git 仓 + 临时 HOME）。fixture：T0–T8 形态的既有任务
（Implemented），events.jsonl 中 task.submitted 的 payload 证据为本机绝对路径。
走一遍现行读面（task_detail + render_task_detail + event_detail_rows）后断言——
  不追溯：事件流水字节不变（payload 不被改写）、不补建 tasks/{id}/evidence/ 文件、
    任务状态不受影响；
  兜底渲染：历史遗留绝对路径引用渲染时标注「外部引用（未入库）」。
被测能力尚未实现：渲染无标注即红态交付（不追溯不变量现行已成立，护栏防实现误迁移）。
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
TASK = "task-t0-legacy"
LEGACY_ABS = r"D:\work\old-ws\evidence\t0-run.log"
DIGEST = "ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12cd34ef56ab12"


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t11-legacy-") as temporary:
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
        git(repo, "config", "user.name", "t11-probe")
        git(repo, "config", "user.email", "t11-probe@example.invalid")

        from aidev.readmodel import task_detail
        from aidev.web import eventcaption, pages

        task_dir = repo / "tasks" / TASK
        task_dir.mkdir(parents=True)
        metadata = {
            "task_id": TASK, "title": "T0 遗留任务", "requirement": "skill-distribution",
            "owner": "nfsnyy", "state": "Implemented", "spec_id": "spec-legacy",
            "spec_pin": None, "lease": None,
            "created_at": "2026-11-06T00:00:00.000Z", "updated_at": "2026-11-08T00:00:00.000Z",
        }
        front = "---\n" + json.dumps(metadata, ensure_ascii=False, indent=2) + "\n---\n"
        (task_dir / "task.md").write_text(front + "# T0 遗留任务\n", encoding="utf-8", newline="\n")
        events_dir = repo / "events"
        events_dir.mkdir(exist_ok=True)
        legacy_event = {
            "event_type": "task.submitted", "task_id": TASK,
            "actor": "agent-t0", "on_behalf_of": "agent-t0",
            "from_state": "In Progress", "to_state": "Implemented",
            "created_at": "2026-11-07T10:00:00.000Z",
            "payload": {
                "report": {"implemented": "T0 实现"},
                "evidence": [{"path": LEGACY_ABS, "sha256": DIGEST}],
            },
        }
        (events_dir / "events.jsonl").write_text(
            json.dumps(legacy_event, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "legacy fixture")
        events_bytes_before = (events_dir / "events.jsonl").read_bytes()
        task_bytes_before = (task_dir / "task.md").read_bytes()

        # 走现行读面：详情 + 时间线 + 事件详情行
        detail = task_detail(str(repo), TASK)
        if not bool(detail):
            failures.append("task_detail 读不到遗留任务")
        else:
            pages.render_task_detail(USER, detail)
            for event in detail.get("events") or []:
                eventcaption.event_detail_rows(event)
                eventcaption.describe_event(event, detail.get("title") or TASK)

        # 不追溯不变量
        if not bool((events_dir / "events.jsonl").read_bytes() == events_bytes_before):
            failures.append("事件流水被改写（历史 payload 必须维持原状）")
        if not bool((task_dir / "task.md").read_bytes() == task_bytes_before):
            failures.append("任务 task.md 被改写（历史任务必须维持原状）")
        if not bool(not (task_dir / "evidence").exists()):
            failures.append("为历史任务补建了 evidence 目录（不得追溯迁移）")
        if not bool(detail and detail.get("state") == "Implemented"):
            failures.append("遗留任务状态应维持 Implemented")

        # 兜底渲染（REQ-3 标注作用于历史引用）
        if not bool(detail):
            failures.append("setup: detail 缺失，跳过渲染标注断言")
        else:
            html = pages.render_task_detail(USER, detail)
            if not bool("外部引用（未入库）" in html):
                failures.append("遗留绝对路径引用渲染缺「外部引用（未入库）」标注")
            rows = eventcaption.event_detail_rows(legacy_event)
            text_legacy = " | ".join(f"{label} {value}" for label, value in rows)
            if not bool("外部引用（未入库）" in text_legacy):
                failures.append(f"遗留事件详情行缺「外部引用（未入库）」标注: {text_legacy!r}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
