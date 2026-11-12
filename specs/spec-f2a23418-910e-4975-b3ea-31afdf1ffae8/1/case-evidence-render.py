"""case-evidence-render：时间线/详情证据渲染仓内相对路径（REQ-3 / AC-03）。

in-proc 直调 eventcaption 事件详情行 + pages 任务详情渲染（临时 git 仓 + 临时 HOME）。
fixture：同一任务两条 task.submitted——新形态（payload 证据 path 为仓内相对路径，
REQ-1 落地后的产物）与历史遗留形态（payload 证据 path 为本机绝对路径）。断言——
  新形态事件详情行：渲染 basename（run.log）、sha256 短码（≥8 位）、完整仓内相对路径
    （悬停/文本可见 tasks/{id}/evidence/run.log）；
  新形态渲染输出不得出现提交者本地工作区绝对路径（盘符/临时目录串）；
  历史遗留绝对路径引用渲染时标注「外部引用（未入库）」；
  caption 人读句不退化（含「证据 1 件」）。
被测能力尚未实现：现行渲染原样输出绝对路径、无标注即红态交付。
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

USER = "nfsnyy"
TASK = "task-t11-render"
RELATIVE_PATH = f"tasks/{TASK}/evidence/run.log"
DIGEST = hashlib.sha256(b"probe run\n").hexdigest()
LEGACY_ABS = r"C:\Users\agent\ws-t8\evidence\local-run.log"


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def make_event(task_id, evidence_path, digest):
    return {
        "event_type": "task.submitted", "task_id": task_id,
        "actor": "agent-t8", "on_behalf_of": "agent-t8",
        "from_state": "In Progress", "to_state": "Implemented",
        "created_at": "2026-11-11T10:00:00.000Z",
        "payload": {
            "report": {"implemented": "探针"},
            "evidence": [{"path": evidence_path, "sha256": digest}],
        },
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t11-render-") as temporary:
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

        # fixture 任务 + 事件（新形态先、遗留后），写读模型可读的最小结构
        task_dir = repo / "tasks" / TASK
        (task_dir / "evidence").mkdir(parents=True)
        (task_dir / "evidence" / "run.log").write_bytes(b"probe run\n")
        metadata = {
            "task_id": TASK, "title": "渲染探针", "requirement": "evidence-store",
            "owner": "nfsnyy", "state": "Implemented", "spec_id": "spec-probe",
            "spec_pin": None, "lease": None,
            "created_at": "2026-11-11T09:00:00.000Z", "updated_at": "2026-11-11T10:00:00.000Z",
        }
        front = "---\n" + json.dumps(metadata, ensure_ascii=False, indent=2) + "\n---\n"
        (task_dir / "task.md").write_text(front + "# 渲染探针\n", encoding="utf-8", newline="\n")
        new_event = make_event(TASK, RELATIVE_PATH, DIGEST)
        legacy_event = make_event(TASK, LEGACY_ABS, DIGEST)
        events_dir = repo / "events"
        events_dir.mkdir(exist_ok=True)
        with (events_dir / "events.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
            for event in (new_event, legacy_event):
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "render fixture")

        # 形态一：新形态事件详情行
        rows_new = eventcaption.event_detail_rows(new_event)
        text_new = " | ".join(f"{label} {value}" for label, value in rows_new)
        if not bool("run.log" in text_new):
            failures.append(f"新形态详情行缺 basename run.log: {text_new!r}")
        if not bool(DIGEST[:8] in text_new):
            failures.append(f"新形态详情行缺 sha256 短码（{DIGEST[:8]}…）: {text_new!r}")
        if not bool(RELATIVE_PATH in text_new):
            failures.append(f"新形态详情行缺完整仓内相对路径（悬停/文本）: {text_new!r}")
        lowered = text_new.lower()
        if not bool("c:\\" not in lowered and str(temporary).lower() not in lowered):
            failures.append(f"新形态详情行出现本地绝对路径: {text_new!r}")

        # 形态二：详情页整页渲染
        detail = task_detail(str(repo), TASK)
        if not bool(detail):
            failures.append("task_detail 读不到渲染探针任务")
        else:
            html = pages.render_task_detail(USER, detail)
            if not bool(RELATIVE_PATH in html):
                failures.append("详情页未渲染仓内相对路径（新形态证据）")
            if not bool("外部引用（未入库）" in html):
                failures.append("详情页对历史遗留绝对路径引用缺「外部引用（未入库）」标注")
            if not bool(str(temporary).lower() not in html.lower()):
                failures.append("详情页出现本机临时目录绝对路径（新提交证据泄漏本地路径）")
            if not bool("证据 1 件" in html):
                failures.append("caption 人读句退化（缺「证据 1 件」）")

        # 形态三：遗留事件详情行标注
        rows_legacy = eventcaption.event_detail_rows(legacy_event)
        text_legacy = " | ".join(f"{label} {value}" for label, value in rows_legacy)
        if not bool("外部引用（未入库）" in text_legacy):
            failures.append(f"遗留绝对路径引用详情行缺「外部引用（未入库）」标注: {text_legacy!r}")

        # 形态四：caption 人读句不退化
        caption = eventcaption.describe_event(new_event, "渲染探针")
        if not bool("证据 1 件" in caption):
            failures.append(f"caption 人读句退化: {caption!r}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
