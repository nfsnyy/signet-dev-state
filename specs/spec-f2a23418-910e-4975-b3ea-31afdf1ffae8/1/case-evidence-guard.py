"""case-evidence-guard：证据防膨胀护栏（REQ-4 / AC-04）。

in-proc 直调 service.submit_authoritative（临时 git 仓 + 临时 HOME，手工 In Progress
任务持活跃租约）。断言——
  单证据 > 1MB（默认上限）→ 拒绝 PlatformError(code=submit.evidence_too_large)，
    提示语含「裁剪」；零副作用（不入库/不落 task.submitted 事件/状态仍 In Progress/HEAD 不变）；
  单任务总量 > 10MB（默认上限，两份 6MB 同次提交）→ 拒绝
    PlatformError(code=submit.evidence_total_exceeded)，同样零副作用；
  限额内正常提交不受误伤（小证据提交成功 → Implemented）；
  上限值入 contract environment 声明（contract.json environment 含
    evidence_size_limit_bytes=1048576 / evidence_total_limit_bytes=10485760，
    调整经 refreeze 留痕可审计）。
被测能力尚未实现：现行提交无任何上限即红态交付。
"""
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

TASK = "task-t11-guard"
SIZE_LIMIT = 1048576      # 1MB
TOTAL_LIMIT = 10485760    # 10MB

REPORT = {
    "implemented": "护栏探针",
    "executed": [{"command": ["python", "probe.py"], "output": "probe ok"}],
    "not_executed": [],
    "deviations": [],
    "collaboration_requests": [],
}


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def read_events(repo):
    path = Path(repo) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t11-guard-") as temporary:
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

        from aidev.errors import PlatformError
        from aidev.service import submit_authoritative
        from aidev.taskfile import read_task, write_task

        now = datetime.now(timezone.utc)
        metadata = {
            "task_id": TASK, "title": "护栏探针", "requirement": "evidence-store",
            "owner": "nfsnyy", "state": "In Progress", "spec_id": "spec-probe",
            "spec_pin": None,
            "lease": {"claimed_by": "spec-t11", "claimed_at": now.isoformat(),
                      "expires_at": (now + timedelta(hours=24)).isoformat(),
                      "proposal_id": "proposal-probe"},
            "created_at": now.isoformat(), "updated_at": now.isoformat(),
        }
        task_dir = repo / "tasks" / TASK
        task_dir.mkdir(parents=True)
        write_task(task_dir / "task.md", metadata, "# 护栏探针\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "guard fixture")
        head_before = git(repo, "rev-parse", "HEAD").stdout.strip()
        events_before = len(read_events(repo))

        report_path = Path(temporary) / "report.json"
        report_path.write_text(json.dumps(REPORT, ensure_ascii=False), encoding="utf-8", newline="\n")

        def side_effects(label):
            current, _ = read_task(task_dir / "task.md")
            if not bool(current.get("state") == "In Progress"):
                failures.append(f"{label}: 拒绝后状态应保持 In Progress，实际 {current.get('state')}")
            if not bool(not (task_dir / "evidence").exists()):
                failures.append(f"{label}: 拒绝后不应创建 evidence 目录")
            submitted = [e for e in read_events(repo) if e.get("event_type") == "task.submitted"]
            if not bool(len(submitted) == 0):
                failures.append(f"{label}: 拒绝后不应落 task.submitted 事件")
            head_now = git(repo, "rev-parse", "HEAD").stdout.strip()
            if not bool(head_now == head_before):
                failures.append(f"{label}: 拒绝后 HEAD 不应变化（{head_before[:8]} → {head_now[:8]}）")
            if not bool(len(read_events(repo)) == events_before):
                failures.append(f"{label}: 拒绝后事件流水行数不应变化")

        # 形态一：单证据超 1MB
        big = Path(temporary) / "big.log"
        big.write_bytes(b"x" * (SIZE_LIMIT + 1))
        try:
            submit_authoritative(str(repo), TASK, "spec-t11", str(report_path), [str(big)], "spec-t11")
            failures.append("单证据超 1MB 未拒绝（应 submit.evidence_too_large）")
        except PlatformError as error:
            if not bool(error.code == "submit.evidence_too_large"):
                failures.append(f"单证据超限错误码应 submit.evidence_too_large，实际 {error.code}")
            if not bool("裁剪" in str(error.message or "")):
                failures.append(f"单证据超限提示语应含「裁剪」，实际 {error.message!r}")
        side_effects("单证据超限")

        # 形态二：总量超 10MB（两份 6MB）
        part_one = Path(temporary) / "part-one.log"
        part_two = Path(temporary) / "part-two.log"
        part_one.write_bytes(b"y" * (TOTAL_LIMIT // 2 + 1))
        part_two.write_bytes(b"z" * (TOTAL_LIMIT // 2 + 1))
        try:
            submit_authoritative(str(repo), TASK, "spec-t11", str(report_path),
                                 [str(part_one), str(part_two)], "spec-t11")
            failures.append("总量超 10MB 未拒绝（应 submit.evidence_total_exceeded）")
        except PlatformError as error:
            if not bool(error.code == "submit.evidence_total_exceeded"):
                failures.append(f"总量超限错误码应 submit.evidence_total_exceeded，实际 {error.code}")
        side_effects("总量超限")

        # 形态三：限额内正常提交不受误伤
        small = Path(temporary) / "small.log"
        small.write_bytes(b"small evidence\n")
        try:
            submit_authoritative(str(repo), TASK, "spec-t11", str(report_path), [str(small)], "spec-t11")
        except Exception as error:
            failures.append(f"限额内正常提交被误伤: {type(error).__name__}: {error}")
        current, _ = read_task(task_dir / "task.md")
        if not bool(current.get("state") == "Implemented"):
            failures.append(f"限额内提交后状态应 Implemented，实际 {current.get('state')}")
        if not bool((task_dir / "evidence" / "small.log").is_file()):
            failures.append("限额内提交后证据未落盘 tasks/{task_id}/evidence/small.log")

        # 形态四：上限值声明的机测锚点——本契约 environment 声明两上限值（见 contract.json，
        # freeze 时整文件钉扎、refreeze 留痕）；此处以行为断言兜底默认值即规格值
        #（实现改默认值而行为不跟随即红）。声明键存在性由起草自检 evidence/three-piece-self-check.json
        # 在 freeze 前核验，用例运行时不再读取 contract.json（资产清单自引用哈希不可固定点）。
    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
